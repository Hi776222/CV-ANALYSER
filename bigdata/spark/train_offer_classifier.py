import json
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, lit, when, concat_ws, trim, coalesce
)

from pyspark.ml import Pipeline
from pyspark.ml.feature import (
    StringIndexer,
    OneHotEncoder,
    RegexTokenizer,
    StopWordsRemover,
    HashingTF,
    IDF,
    VectorAssembler,
)
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import MulticlassClassificationEvaluator


ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT / "data" / "processed" / "jobs_clean.csv"
MODEL_PATH = ROOT / "models" / "offer_classifier_v1"
LABEL_MODEL_PATH = ROOT / "models" / "offer_label_indexer_v1"
REPORT_PATH = ROOT / "outputs" / "reports" / "mllib_offer_classifier_metrics.json"


def main():

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    for path in [MODEL_PATH, LABEL_MODEL_PATH]:
        if path.exists():
            raise FileExistsError(
                f"{path} already exists. Rename or archive it before training."
            )

    spark = (
        SparkSession.builder
        .appName("SmartCV-OfferType-MLlib-Classifier")
        .master("local[2]")
        .config("spark.driver.memory", "3g")
        .config("spark.sql.shuffle.partitions", "8")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    try:
        print("\n========== 1. LOAD DATA ==========")

        df = (
            spark.read
            .option("header", "true")
            .option("multiLine", "true")
            .option("quote", '"')
            .option("escape", '"')
            .option("inferSchema", "true")
            .csv(str(DATA_PATH))
        )

        required = [
            "title",
            "description",
            "category",
            "seniority",
            "language",
            "country",
            "offer_type"
        ]

        df = df.select(*required)

        for name in required:
            df = df.withColumn(
                name,
                trim(col(name).cast("string"))
            )

        df = df.filter(
            col("offer_type").isin("Job", "Internship")
        )

        # Replace missing values in text columns
        for name in ["title", "description"]:
            df = df.withColumn(
                name,
                coalesce(col(name), lit(""))
            )

        # Replace missing and empty categorical values
        for name in [
            "category",
            "seniority",
            "language",
            "country"
        ]:
            df = df.withColumn(
                name,
                when(
                    col(name).isNull() | (trim(col(name)) == ""),
                    lit("UNKNOWN")
                ).otherwise(trim(col(name)))
            )

        df = df.withColumn(
            "text",
            concat_ws(" ", col("title"), col("description"))
        )

        dataset_rows = df.count()

        print("Dataset rows:", dataset_rows)
        print("Offer type distribution:")
        df.groupBy("offer_type").count().show()

        if dataset_rows == 0:
            raise ValueError("No valid Job or Internship rows found.")

        print("\n========== 2. LABEL INDEXING ==========")

        label_indexer = StringIndexer(
            inputCol="offer_type",
            outputCol="label",
            handleInvalid="error"
        )

        label_model = label_indexer.fit(df)
        df = label_model.transform(df)

        labels = label_model.labels

        print(
            "Label mapping:",
            {i: name for i, name in enumerate(labels)}
        )

        if len(labels) != 2:
            raise ValueError(
                f"Expected 2 classes, but found: {labels}"
            )

        train, test = df.randomSplit([0.8, 0.2], seed=42)

        train_rows = train.count()
        test_rows = test.count()

        print("Train rows:", train_rows)
        print("Test rows:", test_rows)

        if train_rows == 0 or test_rows == 0:
            raise ValueError("Train or test dataset is empty.")

        print("\n========== 3. CLASS WEIGHTS ==========")

        class_counts = {
            float(row["label"]): int(row["count"])
            for row in train.groupBy("label").count().collect()
        }

        if len(class_counts) != len(labels):
            raise ValueError(
                "Both classes must be present in the training dataset. "
                f"Found: {class_counts}"
            )

        total_train = sum(class_counts.values())
        number_classes = len(class_counts)

        weights = {
            label: total_train / (number_classes * count)
            for label, count in class_counts.items()
        }

        print("Training class counts:", class_counts)
        print("Class weights:", weights)

        # Assign the correct weight to each label
        weight_expression = lit(1.0)

        for label, weight in weights.items():
            weight_expression = when(
                col("label") == lit(float(label)),
                lit(float(weight))
            ).otherwise(weight_expression)

        train = train.withColumn(
            "class_weight",
            weight_expression
        )

        print("\n========== 4. FEATURE ENGINEERING ==========")

        categorical_cols = [
            "category",
            "seniority",
            "language",
            "country"
        ]

        indexers = [
            StringIndexer(
                inputCol=name,
                outputCol=f"{name}_idx",
                handleInvalid="keep"
            )
            for name in categorical_cols
        ]

        encoder = OneHotEncoder(
            inputCols=[f"{name}_idx" for name in categorical_cols],
            outputCols=[f"{name}_vec" for name in categorical_cols],
            handleInvalid="keep"
        )

        tokenizer = RegexTokenizer(
            inputCol="text",
            outputCol="tokens",
            pattern="\\W+",
            minTokenLength=2
        )

        remover = StopWordsRemover(
            inputCol="tokens",
            outputCol="filtered_tokens"
        )

        hashing = HashingTF(
            inputCol="filtered_tokens",
            outputCol="raw_text_features",
            numFeatures=1 << 16
        )

        idf = IDF(
            inputCol="raw_text_features",
            outputCol="text_features",
            minDocFreq=2
        )

        assembler = VectorAssembler(
            inputCols=[
                "text_features",
                "category_vec",
                "seniority_vec",
                "language_vec",
                "country_vec"
            ],
            outputCol="features"
        )

        print("Text features: title + description")
        print("Text processing: Tokenizer -> StopWordsRemover -> HashingTF -> IDF")
        print("Categorical features:", categorical_cols)
        print("Encoding: StringIndexer -> OneHotEncoder")
        print("Final step: VectorAssembler")

        print("\n========== 5. TRAIN LOGISTIC REGRESSION ==========")

        lr = LogisticRegression(
            featuresCol="features",
            labelCol="label",
            weightCol="class_weight",
            maxIter=30,
            regParam=0.05,
            elasticNetParam=0.0
        )

        pipeline = Pipeline(
            stages=[
                *indexers,
                encoder,
                tokenizer,
                remover,
                hashing,
                idf,
                assembler,
                lr
            ]
        )

        model = pipeline.fit(train)

        print("Training completed successfully.")

        print("\n========== 6. EVALUATION ==========")

        predictions = model.transform(test).cache()

        metrics = {}

        for metric in [
            "accuracy",
            "weightedPrecision",
            "weightedRecall",
            "f1"
        ]:
            evaluator = MulticlassClassificationEvaluator(
                labelCol="label",
                predictionCol="prediction",
                metricName=metric
            )

            metrics[metric] = float(
                evaluator.evaluate(predictions)
            )

            print(f"{metric}: {metrics[metric]:.4f}")

        print("\nConfusion Matrix:")

        matrix = (
            predictions
            .groupBy("label", "prediction")
            .count()
            .orderBy("label", "prediction")
        )

        matrix.show()

        print("\nPer-class metrics:")

        per_class = {}

        for index, class_name in enumerate(labels):

            tp = predictions.filter(
                (col("label") == float(index)) &
                (col("prediction") == float(index))
            ).count()

            fp = predictions.filter(
                (col("label") != float(index)) &
                (col("prediction") == float(index))
            ).count()

            fn = predictions.filter(
                (col("label") == float(index)) &
                (col("prediction") != float(index))
            ).count()

            precision = tp / (tp + fp) if tp + fp else 0.0
            recall = tp / (tp + fn) if tp + fn else 0.0

            class_f1 = (
                2 * precision * recall / (precision + recall)
                if precision + recall else 0.0
            )

            per_class[class_name] = {
                "precision": precision,
                "recall": recall,
                "f1": class_f1,
                "true_positives": tp,
                "false_positives": fp,
                "false_negatives": fn
            }

            print(
                f"{class_name}: "
                f"Precision={precision:.4f}, "
                f"Recall={recall:.4f}, "
                f"F1={class_f1:.4f}"
            )

        print("\n========== 7. SAVE MODEL AND RESULTS ==========")

        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

        model.write().save(str(MODEL_PATH))
        label_model.write().save(str(LABEL_MODEL_PATH))

        report = {
            "project": "SMART CV ANALYZER",
            "algorithm": "Spark MLlib Logistic Regression",
            "target": "offer_type",
            "classes": labels,
            "dataset_rows": dataset_rows,
            "train_rows": train_rows,
            "test_rows": test_rows,
            "features": [
                "title",
                "description",
                "category",
                "seniority",
                "language",
                "country"
            ],
            "feature_engineering": [
                "RegexTokenizer",
                "StopWordsRemover",
                "HashingTF",
                "IDF",
                "StringIndexer",
                "OneHotEncoder",
                "VectorAssembler"
            ],
            "class_weights": {
                labels[int(label)]: float(weight)
                for label, weight in weights.items()
            },
            "metrics": metrics,
            "per_class_metrics": per_class,
            "confusion_matrix": [
                row.asDict() for row in matrix.collect()
            ]
        }

        with open(REPORT_PATH, "w", encoding="utf-8") as file:
            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        predictions.unpersist()

        print("\nModel saved:", MODEL_PATH)
        print("Label indexer saved:", LABEL_MODEL_PATH)
        print("Metrics report saved:", REPORT_PATH)

        print("\nMLlib training and evaluation completed.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
