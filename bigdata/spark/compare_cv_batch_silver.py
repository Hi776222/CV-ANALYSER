import sys
from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip

ROOT = Path(__file__).resolve().parents[2]

builder = (
    SparkSession.builder
    .appName("Compare-CV-Batch-Silver")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

paths = {
    "CV Batch Bronze": ROOT / "data/lake/bronze/cvs_batch",
    "CV Silver": ROOT / "data/lake/silver/cvs",
    "CV Enriched Silver": ROOT / "data/lake/silver/cvs_enriched",
}

try:
    print("\n========== CV BATCH / SILVER COMPARISON ==========")

    batch_path = paths["CV Batch Bronze"]
    if not batch_path.exists():
        raise FileNotFoundError(f"Batch table not found: {batch_path}")

    batch = spark.read.format("delta").load(str(batch_path))
    if "cv_id" not in batch.columns:
        raise ValueError("cv_id column missing from CV Batch Bronze")

    batch_ids = batch.select("cv_id").where("cv_id IS NOT NULL").distinct()
    print(f"\nCV Batch Bronze: {batch_ids.count()} distinct IDs")

    for name in ["CV Silver", "CV Enriched Silver"]:
        path = paths[name]
        print(f"\n--- {name} ---")

        if not path.exists():
            print("Table not found. Skipped.")
            continue

        target = spark.read.format("delta").load(str(path))

        if "cv_id" not in target.columns:
            print("cv_id column missing. Skipped.")
            continue

        target_ids = target.select("cv_id").where("cv_id IS NOT NULL").distinct()

        common = batch_ids.join(target_ids, "cv_id", "inner").count()
        batch_only = batch_ids.join(target_ids, "cv_id", "left_anti").count()
        target_only = target_ids.join(batch_ids, "cv_id", "left_anti").count()

        print(f"Distinct IDs in table: {target_ids.count()}")
        print(f"CVs common with Batch: {common}")
        print(f"CVs only in Batch: {batch_only}")
        print(f"CVs only in existing table: {target_only}")

        if batch_only == 0:
            print("RESULT: All Batch CVs already exist in this table.")
        else:
            print("RESULT: Some Batch CVs are not yet present in this table.")

    print("\nComparison finished. No data was modified.")

finally:
    spark.stop()
