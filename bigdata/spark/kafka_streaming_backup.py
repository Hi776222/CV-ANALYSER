
"""
Smart CV Analyzer
Spark Structured Streaming + Kafka

Lit les offres d'emploi depuis le topic Kafka
et les affiche sous forme de DataFrame.
"""

from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col


# ==========================================
# 1. CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[2]

KAFKA_SERVER = "localhost:9092"
KAFKA_TOPIC = "job-postings"

CHECKPOINT_DIR = (
    ROOT_DIR / "data" / "checkpoints" / "kafka_streaming"
)


# ==========================================
# 2. CREATION DE SPARK SESSION
# ==========================================

spark = (
    SparkSession.builder
    .appName("SmartCVAnalyzer-KafkaStreaming")
    .master("local[*]")
    .config(
        "spark.jars.packages",
        "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.7"
    )
    .config("spark.sql.shuffle.partitions", "2")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")


# ==========================================
# 3. LECTURE DEPUIS KAFKA
# ==========================================

print("\n======================================")
print("SMART CV ANALYZER - SPARK STREAMING")
print("======================================")

print(f"Kafka server : {KAFKA_SERVER}")
print(f"Kafka topic  : {KAFKA_TOPIC}")

kafka_df = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", KAFKA_SERVER)
    .option("subscribe", KAFKA_TOPIC)
    .option("startingOffsets", "earliest")
    .option("failOnDataLoss", "false")
    .option("maxOffsetsPerTrigger", "10")
    .load()
)


# ==========================================
# 4. TRANSFORMATION DU DATAFRAME
# ==========================================

jobs_df = kafka_df.select(
    col("key").cast("string").alias("job_id"),
    col("value").cast("string").alias("job_json"),
    col("topic"),
    col("partition"),
    col("offset"),
    col("timestamp")
)


# ==========================================
# 5. AFFICHAGE DU STREAMING
# ==========================================

CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)

query = (
    jobs_df.writeStream
    .format("console")
    .outputMode("append")
    .option("truncate", "false")
    .option("numRows", 10)
    .option("checkpointLocation", str(CHECKPOINT_DIR))
    .trigger(processingTime="5 seconds")
    .start()
)


# ==========================================
# 6. EXECUTION
# ==========================================

try:
    print("\nSpark écoute Kafka pendant 30 secondes...")
    query.awaitTermination(30000)

finally:
    query.stop()
    spark.stop()

    print("\n======================================")
    print("SPARK STREAMING TERMINE")
    print("======================================")
