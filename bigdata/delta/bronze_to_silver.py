from pathlib import Path
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from delta import configure_spark_with_delta_pip


BASE_DIR = Path(__file__).resolve().parents[2]

BRONZE_PATH = str(BASE_DIR / "data" / "lake" / "bronze" / "job_postings")
SILVER_PATH = str(BASE_DIR / "data" / "lake" / "silver" / "job_postings")


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("Bronze-To-Silver-Job-Postings")
        .master("local[2]")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.shuffle.partitions", "2")
    )

    return configure_spark_with_delta_pip(builder).getOrCreate()


def main():
    if not Path(BRONZE_PATH).exists():
        raise FileNotFoundError(f"Bronze table not found: {BRONZE_PATH}")

    if Path(SILVER_PATH).exists():
        raise FileExistsError(
            f"Silver table already exists. Refusing to overwrite: {SILVER_PATH}"
        )

    spark = create_spark_session()

    try:
        print("\n=== BRONZE TO SILVER: JOB POSTINGS ===")

        bronze_df = spark.read.format("delta").load(BRONZE_PATH)
        bronze_count = bronze_df.count()

        print(f"Bronze rows: {bronze_count}")

        # Normalize string columns without changing the original Bronze data.
        normalized_df = bronze_df

        for column_name, data_type in bronze_df.dtypes:
            if data_type == "string":
                normalized_df = normalized_df.withColumn(
                    column_name,
                    F.trim(F.col(column_name))
                )

        # job_id is mandatory: remove null and empty identifiers.
        valid_df = normalized_df.filter(
            F.col("job_id").isNotNull() & (F.col("job_id") != "")
        )

        # Keep the most recent Kafka record for each job_id.
        ordering = Window.partitionBy("job_id").orderBy(
            F.col("kafka_timestamp").desc_nulls_last(),
            F.col("offset").desc_nulls_last()
        )

        silver_df = (
            valid_df
            .withColumn("_row_number", F.row_number().over(ordering))
            .filter(F.col("_row_number") == 1)
            .drop("_row_number")
        )

        silver_count = silver_df.count()

        print(f"Rows after removing invalid IDs and duplicates: {silver_count}")

        # Create a new Silver Delta table. Never overwrite an existing table.
        (
            silver_df.write
            .format("delta")
            .mode("errorifexists")
            .save(SILVER_PATH)
        )

        # Read back the committed Delta table and validate it.
        result_df = spark.read.format("delta").load(SILVER_PATH)

        total_rows = result_df.count()
        distinct_ids = result_df.select("job_id").distinct().count()
        invalid_ids = result_df.filter(
            F.col("job_id").isNull() | (F.col("job_id") == "")
        ).count()

        print("\n=== SILVER DATA QUALITY CHECKS ===")
        print(f"Bronze rows: {bronze_count}")
        print(f"Silver rows: {total_rows}")
        print(f"Distinct job IDs: {distinct_ids}")
        print(f"Invalid job IDs: {invalid_ids}")

        if total_rows != distinct_ids or invalid_ids != 0:
            raise RuntimeError("Silver data quality validation failed.")

        print("\nSUCCESS: Silver Delta table created and validated.")
        print(f"Location: {SILVER_PATH}")

        result_df.select(
            "job_id", "title", "company", "country", "offer_type"
        ).show(10, truncate=60)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
