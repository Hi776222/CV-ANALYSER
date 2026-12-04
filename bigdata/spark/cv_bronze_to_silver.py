from pathlib import Path

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from delta import configure_spark_with_delta_pip


BASE_DIR = Path(__file__).resolve().parents[2]

BRONZE_PATH = str(BASE_DIR / "data" / "lake" / "bronze" / "cvs")
SILVER_PATH = str(BASE_DIR / "data" / "lake" / "silver" / "cvs")


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("Bronze-To-Silver-Historical-CVs")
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
    if not Path(BRONZE_PATH).exists():
        raise FileNotFoundError(
            f"CV Bronze table not found: {BRONZE_PATH}"
        )

    if Path(SILVER_PATH).exists():
        raise FileExistsError(
            f"CV Silver table already exists. Refusing to overwrite: {SILVER_PATH}"
        )

    spark = create_spark_session()

    try:
        print("\n=== BRONZE TO SILVER: HISTORICAL CVS ===")

        bronze_df = spark.read.format("delta").load(BRONZE_PATH)
        bronze_count = bronze_df.count()

        print(f"Bronze rows: {bronze_count}")

        normalized_df = bronze_df

        # Normalize text fields without modifying the Bronze table.
        for column_name in [
            "cv_id",
            "file_name",
            "file_format",
            "extracted_text",
            "extraction_status",
            "ingestion_type",
            "source_file",
        ]:
            normalized_df = normalized_df.withColumn(
                column_name,
                F.trim(F.col(column_name))
            )

        # Keep only valid CV records with extracted text.
        valid_df = normalized_df.filter(
            F.col("cv_id").isNotNull()
            & (F.col("cv_id") != "")
            & F.col("extracted_text").isNotNull()
            & (F.col("extracted_text") != "")
            & (F.col("extraction_status") == "success")
        )

        valid_count = valid_df.count()

        # Remove duplicate CV IDs while keeping the most recent ingestion.
        ordering = Window.partitionBy("cv_id").orderBy(
            F.col("ingested_at").desc_nulls_last()
        )

        silver_df = (
            valid_df
            .withColumn("_row_number", F.row_number().over(ordering))
            .filter(F.col("_row_number") == 1)
            .drop("_row_number")
            .withColumn(
                "extracted_text",
                F.regexp_replace(
                    F.col("extracted_text"),
                    r"\s+",
                    " "
                )
            )
            .withColumn(
                "text_length",
                F.length(F.col("extracted_text"))
            )
            .withColumn(
                "file_format",
                F.lower(F.col("file_format"))
            )
            .withColumn(
                "processed_at",
                F.current_timestamp()
            )
        )

        silver_count = silver_df.count()

        print(f"Valid rows before deduplication: {valid_count}")
        print(f"Silver rows after deduplication: {silver_count}")

        (
            silver_df.write
            .format("delta")
            .mode("errorifexists")
            .save(SILVER_PATH)
        )

        # Read back the committed Silver table and validate it.
        result_df = spark.read.format("delta").load(SILVER_PATH)

        total_rows = result_df.count()
        distinct_ids = result_df.select("cv_id").distinct().count()

        invalid_rows = result_df.filter(
            F.col("cv_id").isNull()
            | (F.col("cv_id") == "")
            | F.col("extracted_text").isNull()
            | (F.trim(F.col("extracted_text")) == "")
        ).count()

        failed_extractions = result_df.filter(
            F.col("extraction_status") != "success"
        ).count()

        print("\n=== SILVER DATA QUALITY CHECKS ===")
        print(f"Bronze rows: {bronze_count}")
        print(f"Silver rows: {total_rows}")
        print(f"Distinct CV IDs: {distinct_ids}")
        print(f"Invalid rows: {invalid_rows}")
        print(f"Failed extractions: {failed_extractions}")

        if (
            total_rows != distinct_ids
            or invalid_rows != 0
            or failed_extractions != 0
        ):
            raise RuntimeError(
                "CV Silver data quality validation failed."
            )

        print("\nSUCCESS: CV Silver Delta table created and validated.")
        print(f"Location: {SILVER_PATH}")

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
