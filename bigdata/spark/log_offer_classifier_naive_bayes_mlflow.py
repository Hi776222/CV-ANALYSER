
import json
from pathlib import Path
import mlflow

ROOT = Path(__file__).resolve().parents[2]

REPORT = (
    ROOT / "outputs" / "reports" /
    "mllib_offer_classifier_naive_bayes_metrics.json"
)
MODEL = ROOT / "models" / "offer_classifier_naive_bayes_v1"

if not REPORT.exists():
    raise FileNotFoundError(f"Report not found: {REPORT}")

if not MODEL.exists():
    raise FileNotFoundError(f"Model not found: {MODEL}")

data = json.loads(REPORT.read_text(encoding="utf-8"))

mlflow.set_tracking_uri("http://127.0.0.1:5001")
mlflow.set_experiment("SMART_CV_ANALYZER_Offer_Classifier_v2")

with mlflow.start_run(run_name="Spark_MLlib_NaiveBayes"):

    mlflow.set_tags({
        "project": "SMART CV ANALYZER",
        "framework": "Apache Spark MLlib",
        "task": "Offer Type Classification",
        "algorithm": "Naive Bayes",
        "comparison_group": "Offer Classifier v2"
    })

    mlflow.log_params({
        "algorithm": data["algorithm"],
        "target": data["target"],
        "dataset_rows": data["dataset_rows"],
        "train_rows": data["train_rows"],
        "test_rows": data["test_rows"],
        "features": ", ".join(data["features"]),
        "feature_engineering": ", ".join(
            data["feature_engineering"]
        ),
        "class_weights": data["class_weights"],
        "model_type": "multinomial",
        "smoothing": 1.0
    })

    mlflow.log_metrics(data["metrics"])
    mlflow.log_metric(
        "training_time_seconds",
        data["training_time_seconds"]
    )

    for class_name, values in data["per_class_metrics"].items():
        for metric_name in ("precision", "recall", "f1"):
            mlflow.log_metric(
                f"{class_name}_{metric_name}",
                values[metric_name]
            )

    mlflow.log_artifact(
        str(REPORT),
        artifact_path="evaluation"
    )

    mlflow.log_artifacts(
        str(MODEL),
        artifact_path="offer_classifier_naive_bayes_v1"
    )

    print("MLflow Run ID:", mlflow.active_run().info.run_id)

print("Naive Bayes MLflow logging completed successfully.")
