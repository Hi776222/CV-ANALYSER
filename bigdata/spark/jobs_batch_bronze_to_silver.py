from pathlib import Path

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import SparkSession, Window
from pyspark.sql.functions import (
    col, trim, lower, when, lit,
    row_number, coalesce, to_timestamp
)

BASE = Path(__file__).resolve().parents[2]
BRONZE_PATH = str(BASE / "data/lake/bronze/job_postings_batch")
SILVER_PATH = str(BASE / "data/lake/silver/job_postings_batch")

DATE_FORMATS = [
    "yyyy-MM-dd'T'HH:mm:ssXXX",
    "yyyy-MM-dd'T'HH:mm:ss'Z'",
    "yyyy-MM-dd HH:mm:ss",
    "yyyy-MM-dd",
]


def create_spark():
    builder = (
        SparkSession.builder
        .appName("Batch-Bronze-To-Silver-Incremental")
        .config("spark.sql.extensions",
                "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog",
                "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.legacy.timeParserPolicy", "CORRECTED")
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()


def parse_date(source):
    parsed = [
        to_timestamp(col(source), fmt)
        for fmt in DATE_FORMATS
    ]
    result = parsed[0]
    for item in parsed[1:]:
        result = coalesce(result, item)
    return result


def main():
    spark = create_spark()

    try:
        if not DeltaTable.isDeltaTable(spark, BRONZE_PATH):
            raise RuntimeError("Batch Bronze Delta table not found.")

        source = spark.read.format("delta").load(BRONZE_PATH)

        required = {"job_id", "title"}
        missing = required - set(source.columns)
        if missing:
            raise RuntimeError(f"Missing required columns: {missing}")

        cleaned = source

        for name in cleaned.columns:
            if dict(cleaned.dtypes).get(name) == "string":
                cleaned = cleaned.withColumn(
                    name,
                    trim(col(name))
                )

        cleaned = cleaned.filter(
            col("job_id").isNotNull()
            & (col("job_id") != "")
            & col("title").isNotNull()
            & (col("title") != "")
        )

        if "posted_at" in cleaned.columns:
            cleaned = (
                cleaned
                .withColumn("posted_at_raw", col("posted_at").cast("string"))
                .withColumn("posted_at", parse_date("posted_at"))
                .withColumn("date_valid", col("posted_at").isNotNull())
            )

        if "country" in cleaned.columns:
            cleaned = cleaned.withColumn(
                "country",
                when(
                    col("country").isNull() | (col("country") == ""),
                    lit("Uncertain")
                ).otherwise(col("country"))
            )

        if "offer_type" in cleaned.columns:
            cleaned = cleaned.withColumn(
                "offer_type",
                lower(col("offer_type"))
            )

        window = Window.partitionBy("job_id").orderBy(col("job_id"))
        cleaned = (
            cleaned
            .withColumn("_rn", row_number().over(window))
            .filter(col("_rn") == 1)
            .drop("_rn")
            .withColumn("processing_layer", lit("silver"))
        )

        if not DeltaTable.isDeltaTable(spark, SILVER_PATH):
            (
                cleaned.write
                .format("delta")
                .mode("errorifexists")
                .save(SILVER_PATH)
            )
            print("SUCCESS: Initial Batch Silver created.")
        else:
            target = DeltaTable.forPath(spark, SILVER_PATH)

            target_columns = set(
                spark.read.format("delta").load(SILVER_PATH).columns
            )
            source_columns = set(cleaned.columns)

            if source_columns != target_columns:
                raise RuntimeError(
                    "Schema mismatch. No Silver data was modified. "
                    f"Source-only={source_columns - target_columns}; "
                    f"Target-only={target_columns - source_columns}"
                )

            (
                target.alias("t")
                .merge(
                    cleaned.alias("s"),
                    "t.job_id = s.job_id"
                )
                .whenNotMatchedInsertAll()
                .execute()
            )

            print("SUCCESS: Batch Silver incrementally updated.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()