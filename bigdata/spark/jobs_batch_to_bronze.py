import shutil
from pathlib import Path

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType,
    IntegerType, LongType, TimestampType
)

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_PATH = BASE_DIR / "data/staging/batch/jobs/jobs_clean.csv"
BRONZE_PATH = BASE_DIR / "data/lake/bronze/job_postings_batch"

# Copie locale au conteneur : Spark ne lit plus depuis le volume Windows
LOCAL_PATH = Path("/tmp/jobs_clean.csv")

JOB_COLUMNS = [
    "job_id", "title", "company", "company_domain",
    "location", "location_data", "country", "description",
    "url", "category", "seniority", "language", "salary",
    "contract_type", "posted_at", "offer_type", "source_dataset"
]

schema = StructType([
    StructField(name, StringType(), True)
    for name in JOB_COLUMNS
])


def copy_to_local():
    with open(SOURCE_PATH, "rb") as fin, open(LOCAL_PATH, "wb") as fout:
        shutil.copyfileobj(fin, fout, length=64 * 1024)  # petits blocs


def create_spark():
    builder = (
        SparkSession.builder
        .appName("SmartCV-Jobs-Historical-Batch")
        .master("local[2]")
        .config("spark.sql.extensions",
                "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog",
                "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.shuffle.partitions", "2")
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()


def main():
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(f"NiFi file not found: {SOURCE_PATH}")

    copy_to_local()

    spark = create_spark()

    try:
        print("\n=== NIFI -> SPARK -> DELTA BRONZE (BATCH) ===")
        print(f"Source: {SOURCE_PATH}")
        print(f"Local copy: {LOCAL_PATH}")
        print(f"Target: {BRONZE_PATH}")

        source_df = (
            spark.read.format("csv")
            .option("header", "true")
            .option("multiLine", "true")
            .option("quote", '"')
            .option("escape", '"')
            .schema(schema)
            .load(f"file://{LOCAL_PATH}")
        )

        missing = [c for c in JOB_COLUMNS if c not in source_df.columns]
        if missing:
            raise ValueError(f"Missing columns: {missing}")

        source_count = source_df.count()

        valid_df = source_df.filter(
            F.col("job_id").isNotNull()
            & (F.trim(F.col("job_id")) != "")
        )

        invalid_count = source_count - valid_df.count()
        duplicate_count = (
            valid_df.groupBy("job_id")
            .count()
            .filter(F.col("count") > 1)
            .count()
        )

        # Keep one record per job_id inside this batch.
        clean_df = valid_df.dropDuplicates(["job_id"])

        batch_df = clean_df.select(
            *[F.col(c) for c in JOB_COLUMNS],
            F.lit("nifi-batch").alias("topic"),
            F.lit(None).cast(IntegerType()).alias("partition"),
            F.lit(None).cast(LongType()).alias("offset"),
            F.lit(None).cast(TimestampType()).alias("kafka_timestamp"),
            F.to_json(
                F.struct(*[F.col(c) for c in JOB_COLUMNS])
            ).alias("raw_json")
        )

        print(f"Source rows: {source_count}")
        print(f"Invalid IDs: {invalid_count}")
        print(f"Duplicate IDs in source: {duplicate_count}")
        print(f"Unique valid batch rows: {batch_df.count()}")

        if BRONZE_PATH.exists():
            if not DeltaTable.isDeltaTable(spark, str(BRONZE_PATH)):
                raise RuntimeError(
                    f"Target exists but is not a Delta table: {BRONZE_PATH}"
                )

            existing_df = spark.read.format("delta").load(str(BRONZE_PATH))
            existing_ids = existing_df.select("job_id").distinct()

            new_df = batch_df.join(existing_ids, "job_id", "left_anti")
            added_count = new_df.count()

            if added_count > 0:
                new_df.write.format("delta").mode("append").save(str(BRONZE_PATH))
        else:
            batch_df.write.format("delta").mode("errorifexists").save(
                str(BRONZE_PATH)
            )
            added_count = batch_df.count()

        result = spark.read.format("delta").load(str(BRONZE_PATH))

        total = result.count()
        distinct_ids = result.select("job_id").distinct().count()

        print("\n=== BATCH BRONZE VALIDATION ===")
        print(f"New rows added: {added_count}")
        print(f"Total Bronze Batch rows: {total}")
        print(f"Distinct job IDs: {distinct_ids}")

        if total != distinct_ids:
            raise RuntimeError("Duplicate IDs detected in Batch Bronze.")

        print("\nSUCCESS: NiFi Batch data stored in Delta Bronze.")
        print(f"Location: {BRONZE_PATH}")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()