
import json
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit, when, concat_ws, trim, coalesce

from pyspark.ml import Pipeline
from pyspark.ml.feature import (
    StringIndexer,
    StringIndexerModel,
    OneHotEncoder,
    RegexTokenizer,
    StopWordsRemover,
    HashingTF,
    IDF,
    VectorAssembler,
)
from pyspark.ml.classification import NaiveBayes
from pyspark.ml.evaluation import MulticlassClassificationEvaluator


ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT / "data" / "processed" / "jobs_clean.csv"

LABEL_MODEL_PATH = ROOT / "models" / "offer_label_indexer_v1"

MODEL_PATH = ROOT / "models" / "offer_classifier_naive_bayes_v1"

REPORT_PATH = (
    ROOT / "outputs" / "reports" /
    "mllib_offer_classifier_naive_bayes_metrics.json"
)


def main():

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    if not LABEL_MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Label model not found: {LABEL_MODEL_PATH}"
        )

    if MODEL_PATH.exists():
        raise FileExistsError(
            f"Model already exists: {MODEL_PATH}. "
            "Do not overwrite an existing experiment."
        )

    spark = (
        SparkSession.builder
        .appName("SmartCV-OfferType-NaiveBayes")
        .master("local[2]")
        .config("spark.driver.memory", "3g")
        .config("spark.sql.shuffle.partitions", "8")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    try:
        print("\n========== 1. LOAD DATA ==========")

        required = [
            "title",
            "description",
            "category",
            "seniority",
            "language",
            "country",
            "offer_type"
        ]

        df = (
            spark.read
            .option("header", "true")
            .option("multiLine", "true")
            .option("quote", '"')
            .option("escape", '"')
            .option("inferSchema", "true")
            .csv(str(DATA_PATH))
            .select(*required)
        )

        for name in required:
            df = df.withColumn(
                name,
                trim(col(name).cast("string"))
            )

        df = df.filter(
            col("offer_type").isin("Job", "Internship")
        )

        for name in ["title", "description"]:
            df = df.withColumn(
                name,
                coalesce(col(name), lit(""))
            )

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
        df.groupBy("offer_type").count().show()

        if dataset_rows == 0:
            raise ValueError("No valid rows found.")

        print("\n========== 2. LABEL INDEXING ==========")

        label_model = StringIndexerModel.load(
            str(LABEL_MODEL_PATH)
        )

        df = label_model.transform(df)
        labels = label_model.labels

        if len(labels) != 2:
            raise ValueError(f"Expected 2 classes, found: {labels}")

        print("Label mapping:", {
            i: name for i, name in enumerate(labels)
        })

        train, test = df.randomSplit([0.8, 0.2], seed=42)

        train_rows = train.count()
        test_rows = test.count()

        print("Train rows:", train_rows)
        print("Test rows:", test_rows)

        if train_rows == 0 or test_rows == 0:
            raise ValueError("Train or test is empty.")

        print("\n========== 3. FEATURE ENGINEERING ==========")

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

        print("\n========== 4. TRAIN NAIVE BAYES ==========")

        nb = NaiveBayes(
            featuresCol="features",
            labelCol="label",
            modelType="multinomial",
            smoothing=1.0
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
                nb
            ]
        )

        start_time = time.perf_counter()

        model = pipeline.fit(train)

        training_time = time.perf_counter() - start_time

        print("Training completed.")
        print(f"Training time: {training_time:.2f} seconds")

        print("\n========== 5. EVALUATION ==========")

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

        matrix = (
            predictions
            .groupBy("label", "prediction")
            .count()
            .orderBy("label", "prediction")
        )

        print("\nConfusion Matrix:")
        matrix.show()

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

        print("\n========== 6. SAVE MODEL AND REPORT ==========")

        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

        model.write().save(str(MODEL_PATH))

        report = {
            "project": "SMART CV ANALYZER",
            "algorithm": "Spark MLlib Naive Bayes",
            "target": "offer_type",
            "classes": labels,
            "dataset_rows": dataset_rows,
            "train_rows": train_rows,
            "test_rows": test_rows,
            "training_time_seconds": training_time,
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
            "class_weights": "Not used; NaiveBayes does not support weightCol",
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
        print("Report saved:", REPORT_PATH)
        print("\nNaive Bayes training completed successfully.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
