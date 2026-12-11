import os
import sys
from pathlib import Path

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, trim, lower, current_timestamp, lit
from pyspark.sql.types import (
    StructType, StructField, StringType, IntegerType
)
from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
ROOT = Path(__file__).resolve().parents[2]

SOURCE_PATH = ROOT / "data" / "staging" / "batch" / "cvs" / "cv_text_clean.csv"
BRONZE_PATH = ROOT / "data" / "lake" / "bronze" / "cvs_batch"

schema = StructType([
    StructField("cv_id", StringType(), True),
    StructField("file_name", StringType(), True),
    StructField("file_format", StringType(), True),
    StructField("extracted_text", StringType(), True),
    StructField("text_length", IntegerType(), True),
    StructField("extraction_status", StringType(), True),
])

builder = (
    SparkSession.builder
    .appName("SmartCV-NiFi-CV-Batch-To-Delta-Bronze")
    .config(
        "spark.sql.extensions",
        "io.delta.sql.DeltaSparkSessionExtension"
    )
    .config(
        "spark.sql.catalog.spark_catalog",
        "org.apache.spark.sql.delta.catalog.DeltaCatalog"
    )
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

try:
    print("=" * 60)
    print("SMART CV ANALYZER - NIFI CV BATCH TO DELTA BRONZE")
    print("=" * 60)

    if not SOURCE_PATH.exists():
        raise FileNotFoundError(f"CV file not found: {SOURCE_PATH}")

    print(f"Source: {SOURCE_PATH}")
    print(f"Target: {BRONZE_PATH}")

    df = (
        spark.read
        .option("header", True)
        .option("multiLine", True)
        .option("escape", '"')
        .schema(schema)
        .csv(str(SOURCE_PATH))
    )

    source_count = df.count()
    print(f"\nSource rows: {source_count}")

    df = df.withColumn("cv_id", trim(col("cv_id")))

    invalid = df.filter(
        col("cv_id").isNull() |
        (col("cv_id") == "") |
        col("extracted_text").isNull() |
        (trim(col("extracted_text")) == "") |
        (lower(trim(col("extraction_status"))) != "success")
    )

    invalid_count = invalid.count()
    print(f"Invalid CVs: {invalid_count}")

    valid = df.filter(
        col("cv_id").isNotNull() &
        (col("cv_id") != "") &
        col("extracted_text").isNotNull() &
        (trim(col("extracted_text")) != "") &
        (lower(trim(col("extraction_status"))) == "success")
    )

    duplicate_count = (
        valid.groupBy("cv_id").count()
        .filter(col("count") > 1)
        .count()
    )
    print(f"Duplicate CV ID groups: {duplicate_count}")

    valid = valid.dropDuplicates(["cv_id"])

    valid = (
        valid
        .withColumn("ingestion_type", lit("nifi_batch"))
        .withColumn("source_file", lit("cv_text_clean.csv"))
        .withColumn("ingested_at", current_timestamp())
    )

    if BRONZE_PATH.exists():
        if not DeltaTable.isDeltaTable(spark, str(BRONZE_PATH)):
            raise RuntimeError("Target exists but is not a valid Delta table.")

        existing = spark.read.format("delta").load(str(BRONZE_PATH))
        existing_ids = existing.select("cv_id").distinct()

        new_cvs = valid.join(existing_ids, on="cv_id", how="left_anti")
        new_count = new_cvs.count()

        if new_count > 0:
            new_cvs.write.format("delta").mode("append").save(str(BRONZE_PATH))
    else:
        new_count = valid.count()
        if new_count > 0:
            valid.write.format("delta").mode("errorifexists").save(str(BRONZE_PATH))

    result = spark.read.format("delta").load(str(BRONZE_PATH))
    total_count = result.count()
    distinct_count = result.select("cv_id").distinct().count()

    print("\n========== VALIDATION ==========")
    print(f"New CVs added: {new_count}")
    print(f"Total Bronze Batch CVs: {total_count}")
    print(f"Distinct CV IDs: {distinct_count}")

    if total_count != distinct_count:
        raise RuntimeError("Duplicate CV IDs detected in Delta Bronze.")

    if invalid_count > 0:
        raise RuntimeError("Some CV records are invalid. Check the source file.")

    print("\nSUCCESS: NiFi CV Batch data stored in Delta Bronze.")
    print(f"Location: {BRONZE_PATH}")

finally:
    spark.stop()
