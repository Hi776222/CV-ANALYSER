from pathlib import Path
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, countDistinct

builder = (
    SparkSession.builder
    .appName("Check-Streaming-Duplicates")
    .master("local[2]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

path = str(Path("data/lake/bronze/job_postings_streaming").resolve())
df = spark.read.format("delta").load(path)

print("TOTAL ROWS:", df.count())
print("DISTINCT JOB IDs:", df.select("job_id").distinct().count())
print("DISTINCT URLS:", df.select("url").distinct().count())

spark.stop()
