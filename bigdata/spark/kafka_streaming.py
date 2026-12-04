
"""
Smart CV Analyzer
Spark Structured Streaming + Kafka

Objectifs:
- Lire les offres d'emploi depuis Kafka.
- Parser les messages JSON.
- Extraire les informations des offres.
- Conserver les metadonnees Kafka.
- Afficher les donnees dans Spark Console.

Architecture:
NiFi -> Kafka -> Spark Structured Streaming
"""

from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
)


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

KAFKA_SERVER = "localhost:9092"
KAFKA_TOPIC = "job-postings"

CHECKPOINT_DIR = (
    ROOT_DIR
    / "data"
    / "checkpoints"
    / "kafka_streaming_v2"
)

MAX_OFFSETS_PER_TRIGGER = 10
STREAMING_DURATION_MS = 30000


# ==================================================
# 2. SCHEMA JSON DES OFFRES D'EMPLOI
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
# 3. CREATION DE LA SESSION SPARK
# ==================================================

spark = (
    SparkSession.builder
    .appName("SmartCVAnalyzer-KafkaStreaming-V2")
    .master("local[*]")
    .config(
        "spark.jars.packages",
        "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.7"
    )
    .config("spark.sql.shuffle.partitions", "2")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")


# ==================================================
# 4. LECTURE DU STREAM KAFKA
# ==================================================

print("\n" + "=" * 60)
print("SMART CV ANALYZER - SPARK STRUCTURED STREAMING")
print("=" * 60)

print(f"Kafka server : {KAFKA_SERVER}")
print(f"Kafka topic  : {KAFKA_TOPIC}")
print(f"Checkpoint   : {CHECKPOINT_DIR}")

kafka_df = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", KAFKA_SERVER)
    .option("subscribe", KAFKA_TOPIC)
    .option("startingOffsets", "earliest")
    .option("failOnDataLoss", "false")
    .option(
        "maxOffsetsPerTrigger",
        MAX_OFFSETS_PER_TRIGGER
    )
    .load()
)


# ==================================================
# 5. CONVERSION ET PARSING JSON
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
    col("timestamp"),
)


# ==================================================
# 6. EXTRACTION DES COLONNES
# ==================================================

jobs_df = parsed_df.select(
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

    # Kafka metadata
    col("topic"),
    col("partition"),
    col("offset"),
    col("timestamp"),

    # Original JSON for traceability
    col("raw_json"),
)


# ==================================================
# 7. PREPARATION DU CHECKPOINT
# ==================================================

CHECKPOINT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==================================================
# 8. AFFICHAGE DU STREAMING
# ==================================================

query = (
    jobs_df.writeStream
    .format("console")
    .outputMode("append")
    .option("truncate", "true")
    .option("numRows", 10)
    .option(
        "checkpointLocation",
        str(CHECKPOINT_DIR)
    )
    .trigger(processingTime="5 seconds")
    .start()
)


# ==================================================
# 9. EXECUTION DU STREAMING
# ==================================================

try:

    print("\nSpark ecoute Kafka pendant 30 secondes...")
    print("En attente des micro-batches...\n")

    query.awaitTermination(
        STREAMING_DURATION_MS
    )

except KeyboardInterrupt:

    print("\nArret demande par l'utilisateur.")

finally:

    if query.isActive:
        query.stop()

    spark.stop()

    print("\n" + "=" * 60)
    print("SPARK STREAMING TERMINE")
    print("=" * 60)
