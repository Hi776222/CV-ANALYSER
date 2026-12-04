from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    IntegerType,
)
from delta import configure_spark_with_delta_pip


BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_PATH = BASE_DIR / "data" / "processed" / "cv_text_clean.csv"
BRONZE_PATH = str(BASE_DIR / "data" / "lake" / "bronze" / "cvs")


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("CV-Historical-Batch-To-Bronze")
        .master("local[2]")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        .config("spark.sql.shuffle.partitions", "2")
    )

    return configure_spark_with_delta_pip(builder).getOrCreate()


def main():
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(
            f"CV source file not found: {SOURCE_PATH}"
        )

    if Path(BRONZE_PATH).exists():
        raise FileExistsError(
            f"CV Bronze table already exists. Refusing to overwrite: {BRONZE_PATH}"
        )

    schema = StructType([
        StructField("cv_id", StringType(), True),
        StructField("file_name", StringType(), True),
        StructField("file_format", StringType(), True),
        StructField("extracted_text", StringType(), True),
        StructField("text_length", IntegerType(), True),
        StructField("extraction_status", StringType(), True),
    ])

    spark = create_spark_session()

    try:
        print("\n=== CV HISTORICAL BATCH INGESTION ===")

        source_df = (
            spark.read
            .format("csv")
            .option("header", "true")
            .option("multiLine", "true")
            .option("quote", '"')
            .option("escape", '"')
            .schema(schema)
            .load(str(SOURCE_PATH))
        )

        source_count = source_df.count()
        print(f"Source CV rows: {source_count}")

        required_columns = [
            "cv_id",
            "file_name",
            "file_format",
            "extracted_text",
            "text_length",
            "extraction_status",
        ]

        missing_columns = [
            column for column in required_columns
            if column not in source_df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required columns: {missing_columns}"
            )

        invalid_rows = source_df.filter(
            F.col("cv_id").isNull()
            | (F.trim(F.col("cv_id")) == "")
            | F.col("extracted_text").isNull()
            | (F.trim(F.col("extracted_text")) == "")
        ).count()

        duplicate_ids = (
            source_df.groupBy("cv_id")
            .count()
            .filter(F.col("count") > 1)
            .count()
        )

        failed_extractions = source_df.filter(
            F.col("extraction_status") != "success"
        ).count()

        print(f"Invalid rows: {invalid_rows}")
        print(f"Duplicate CV IDs: {duplicate_ids}")
        print(f"Failed extractions: {failed_extractions}")

        if source_count != 100:
            raise RuntimeError(
                f"Expected 100 historical CVs, found {source_count}"
            )

        if invalid_rows > 0 or duplicate_ids > 0 or failed_extractions > 0:
            raise RuntimeError(
                "CV source quality validation failed."
            )

        bronze_df = (
            source_df
            .withColumn(
                "ingestion_type",
                F.lit("historical_batch")
            )
            .withColumn(
                "source_file",
                F.lit("cv_text_clean.csv")
            )
            .withColumn(
                "ingested_at",
                F.current_timestamp()
            )
        )

        (
            bronze_df.write
            .format("delta")
            .mode("errorifexists")
            .save(BRONZE_PATH)
        )

        result_df = spark.read.format("delta").load(BRONZE_PATH)

        bronze_count = result_df.count()
        distinct_ids = result_df.select("cv_id").distinct().count()
        batch_count = result_df.filter(
            F.col("ingestion_type") == "historical_batch"
        ).count()

        print("\n=== CV BRONZE VALIDATION ===")
        print(f"Source rows: {source_count}")
        print(f"Bronze rows: {bronze_count}")
        print(f"Distinct CV IDs: {distinct_ids}")
        print(f"Historical batch rows: {batch_count}")

        if (
            bronze_count != source_count
            or distinct_ids != source_count
            or batch_count != source_count
        ):
            raise RuntimeError(
                "CV Bronze validation failed."
            )

        print("\nSUCCESS: Historical CVs ingested into Bronze Delta.")
        print(f"Location: {BRONZE_PATH}")

        result_df.select(
            "cv_id",
            "file_name",
            "file_format",
            "text_length",
            "ingestion_type"
        ).show(10, truncate=False)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
