"""
Smart CV Analyzer
Kafka -> Spark Structured Streaming -> Delta Lake Bronze

Architecture:
NiFi -> Kafka -> Spark -> Delta Bronze
"""

from pathlib import Path

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json
from pyspark.sql.types import StructType, StructField, StringType


# ==================================================
# 1. PATHS AND CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

KAFKA_SERVER = "localhost:9092"
KAFKA_TOPIC = "job-postings"

BRONZE_PATH = ROOT_DIR / "data" / "lake" / "bronze" / "job_postings"
CHECKPOINT_DIR = ROOT_DIR / "data" / "checkpoints" / "bronze_job_postings"

MAX_OFFSETS_PER_TRIGGER = 100


# ==================================================
# 2. JOB JSON SCHEMA
# ==================================================

job_schema = StructType([
    StructField("job_id", StringType(), True),
    StructField("title", StringType(), True),
    StructField("company", StringType(), True),
    StructField("company_domain", StringType(), True),
    StructField("location", StringType(), True),
    StructField("location_data", StringType(), True),
    StructField("country", StringType(), True),
    StructField("description", StringType(), True),
    StructField("url", StringType(), True),
    StructField("category", StringType(), True),
    StructField("seniority", StringType(), True),
    StructField("language", StringType(), True),
    StructField("salary", StringType(), True),
    StructField("contract_type", StringType(), True),
    StructField("posted_at", StringType(), True),
    StructField("offer_type", StringType(), True),
    StructField("source_dataset", StringType(), True),
])


# ==================================================
# 3. SPARK + DELTA SESSION
# ==================================================

builder = (
    SparkSession.builder
    .appName("SmartCVAnalyzer-Kafka-to-Bronze")
    .master("local[2]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config(
        "spark.sql.catalog.spark_catalog",
        "org.apache.spark.sql.delta.catalog.DeltaCatalog"
    )
    .config("spark.sql.shuffle.partitions", "2")
)

spark = configure_spark_with_delta_pip(
    builder,
    extra_packages=[
        "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.7"
    ]
).getOrCreate()
spark.sparkContext.setLogLevel("WARN")


# ==================================================
# 4. READ KAFKA STREAM
# ==================================================

print("\n" + "=" * 65)
print("SMART CV ANALYZER - KAFKA TO DELTA BRONZE")
print("=" * 65)

print(f"Kafka       : {KAFKA_SERVER}")
print(f"Topic       : {KAFKA_TOPIC}")
print(f"Bronze path : {BRONZE_PATH}")
print(f"Checkpoint  : {CHECKPOINT_DIR}")

kafka_df = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", KAFKA_SERVER)
    .option("subscribe", KAFKA_TOPIC)
    .option("startingOffsets", "earliest")
    .option("failOnDataLoss", "false")
    .option("maxOffsetsPerTrigger", MAX_OFFSETS_PER_TRIGGER)
    .load()
)


# ==================================================
# 5. PARSE JSON AND PRESERVE KAFKA METADATA
# ==================================================

parsed_df = kafka_df.select(
    from_json(
        col("value").cast("string"),
        job_schema
    ).alias("job"),
    col("value").cast("string").alias("raw_json"),
    col("topic"),
    col("partition"),
    col("offset"),
    col("timestamp").alias("kafka_timestamp"),
)

bronze_df = parsed_df.select(
    col("job.job_id").alias("job_id"),
    col("job.title").alias("title"),
    col("job.company").alias("company"),
    col("job.company_domain").alias("company_domain"),
    col("job.location").alias("location"),
    col("job.location_data").alias("location_data"),
    col("job.country").alias("country"),
    col("job.description").alias("description"),
    col("job.url").alias("url"),
    col("job.category").alias("category"),
    col("job.seniority").alias("seniority"),
    col("job.language").alias("language"),
    col("job.salary").alias("salary"),
    col("job.contract_type").alias("contract_type"),
    col("job.posted_at").alias("posted_at"),
    col("job.offer_type").alias("offer_type"),
    col("job.source_dataset").alias("source_dataset"),
    col("topic"),
    col("partition"),
    col("offset"),
    col("kafka_timestamp"),
    col("raw_json"),
)


# ==================================================
# 6. CREATE DIRECTORIES
# ==================================================

BRONZE_PATH.parent.mkdir(parents=True, exist_ok=True)
CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# 7. WRITE STREAM TO DELTA BRONZE
# ==================================================

query = (
    bronze_df.writeStream
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", str(CHECKPOINT_DIR))
    .trigger(processingTime="10 seconds")
    .start(str(BRONZE_PATH))
)


# ==================================================
# 8. RUN STREAMING
# ==================================================

try:
    print("\nStreaming Kafka vers Delta Bronze...")
    print("Appuie sur CTRL+C pour arrÃªter proprement.\n")

    query.awaitTermination()

except KeyboardInterrupt:
    print("\nArrÃªt demandÃ© par l'utilisateur.")

finally:
    if query.isActive:
        query.stop()

    spark.stop()

    print("\nKafka to Bronze stopped.")


