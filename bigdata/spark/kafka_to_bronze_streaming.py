
"""
SMART CV ANALYZER
NiFi -> Kafka -> Spark Structured Streaming -> Delta Bronze

Streaming مستقل تماماً عن Batch.
"""

from pathlib import Path

from delta import configure_spark_with_delta_pip

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    from_json,
    current_timestamp,
    sha2,
    coalesce,
    trim,
)
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
)


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

KAFKA_SERVER = "localhost:9092"
KAFKA_TOPIC = "job-postings-streaming"

BRONZE_PATH = (
    ROOT_DIR
    / "data"
    / "lake"
    / "bronze"
    / "job_postings_streaming"
)

CHECKPOINT_DIR = (
    ROOT_DIR
    / "data"
    / "checkpoints"
    / "job_postings_streaming"
)


# ============================================================
# 2. KAFKA JSON SCHEMA
# ============================================================

job_schema = StructType([
    StructField("job_title", StringType(), True),
    StructField("job_url", StringType(), True),
    StructField("job_guid", StringType(), True),
    StructField("job_pubDate", StringType(), True),
    StructField("job_description", StringType(), True),
])


# ============================================================
# 3. SPARK SESSION + DELTA LAKE
# ============================================================

builder = (
    SparkSession.builder
    .appName("SmartCVAnalyzer-Streaming-Bronze")
    .master("local[2]")
    .config(
        "spark.sql.extensions",
        "io.delta.sql.DeltaSparkSessionExtension",
    )
    .config(
        "spark.sql.catalog.spark_catalog",
        "org.apache.spark.sql.delta.catalog.DeltaCatalog",
    )
    .config("spark.sql.shuffle.partitions", "2")
)

spark = configure_spark_with_delta_pip(
    builder,
    extra_packages=[
        "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.7"
    ],
).getOrCreate()

spark.sparkContext.setLogLevel("WARN")


# ============================================================
# 4. STARTUP INFORMATION
# ============================================================

print("=" * 65)
print("SMART CV ANALYZER - STREAMING TO DELTA BRONZE")
print(f"Kafka topic: {KAFKA_TOPIC}")
print(f"Bronze: {BRONZE_PATH}")
print(f"Checkpoint: {CHECKPOINT_DIR}")
print("=" * 65)


# ============================================================
# 5. READ FROM KAFKA
# ============================================================

kafka_df = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", KAFKA_SERVER)
    .option("subscribe", KAFKA_TOPIC)
    .option("startingOffsets", "earliest")
    .option("failOnDataLoss", "false")
    .option("maxOffsetsPerTrigger", "100")
    .load()
)


# ============================================================
# 6. PARSE JSON MESSAGES
# ============================================================

parsed_df = kafka_df.select(
    from_json(
        col("value").cast("string"),
        job_schema,
    ).alias("job"),

    col("value").cast("string").alias("raw_json"),
    col("topic"),
    col("partition"),
    col("offset"),
    col("timestamp").alias("kafka_timestamp"),
)


# ============================================================
# 7. BRONZE DATAFRAME
# ============================================================

bronze_df = parsed_df.select(
    col("job.job_title").alias("title"),
    col("job.job_url").alias("url"),
    col("job.job_guid").alias("job_guid"),
    col("job.job_pubDate").alias("posted_at"),
    col("job.job_description").alias("description"),
    col("topic"),
    col("partition"),
    col("offset"),
    col("kafka_timestamp"),
    col("raw_json"),
)


# ============================================================
# 8. GENERATE JOB ID
# ============================================================

bronze_df = (
    bronze_df
    .withColumn(
        "job_id",
        coalesce(
            col("job_guid"),
            sha2(col("raw_json"), 256),
        ),
    )
    .withColumn(
        "ingestion_timestamp",
        current_timestamp(),
    )
)


# ============================================================
# 9. DATA QUALITY FILTERING
# ============================================================

bronze_df = bronze_df.filter(
    col("title").isNotNull()
    & (trim(col("title")) != "")
    & col("url").isNotNull()
    & (trim(col("url")) != "")
    & col("job_id").isNotNull()
    & (trim(col("job_id")) != "")
)


# ============================================================
# 10. CREATE STREAMING DIRECTORIES
# ============================================================

BRONZE_PATH.parent.mkdir(
    parents=True,
    exist_ok=True,
)

CHECKPOINT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# 11. WRITE TO DELTA BRONZE
# ============================================================

query = (
    bronze_df.writeStream
    .format("delta")
    .outputMode("append")
    .option(
        "checkpointLocation",
        str(CHECKPOINT_DIR),
    )
    .trigger(processingTime="10 seconds")
    .start(str(BRONZE_PATH))
)


# ============================================================
# 12. RUN STREAMING SAFELY
# ============================================================

try:
    print("\nSpark is listening to Kafka...")
    print("Press CTRL+C to stop safely.\n")

    query.awaitTermination()

except KeyboardInterrupt:
    print("\nStopping streaming...")

finally:
    try:
        if query.isActive:
            query.stop()
    except Exception as exc:
        print(f"Streaming query cleanup warning: {exc}")

    try:
        spark.stop()
    except Exception as exc:
        print(f"Spark cleanup warning: {exc}")

    print("Streaming stopped.")
