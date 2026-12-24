from pathlib import Path
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, trim

builder = (
    SparkSession.builder
    .appName("Check-Streaming-Bronze")
    .master("local[2]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

path = str(Path("data/lake/bronze/job_postings_streaming").resolve())
df = spark.read.format("delta").load(path)

total = df.count()
valid = df.filter(
    col("title").isNotNull()
    & (trim(col("title")) != "")
    & col("url").isNotNull()
    & (trim(col("url")) != "")
).count()

print("\n========== STREAMING BRONZE CHECK ==========")
print("TOTAL ROWS:", total)
print("VALID JOBS:", valid)
print("INVALID JOBS:", total - valid)
print("\nSAMPLE JOBS:")
df.select("title", "url").show(5, truncate=60)
print("============================================")

spark.stop()
