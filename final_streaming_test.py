from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip

builder = (
    SparkSession.builder
    .appName("FinalStreamingAudit")
    .master("local[2]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()

paths = {
    "BRONZE": "data/lake/bronze/job_postings_streaming",
    "SILVER": "data/lake/silver/job_postings_streaming",
    "GOLD_OVERVIEW": "data/lake/gold/job_postings_streaming/overview",
    "GOLD_BY_DATE": "data/lake/gold/job_postings_streaming/by_date",
    "GOLD_BY_TITLE": "data/lake/gold/job_postings_streaming/by_title",
}

for name, path in paths.items():
    try:
        df = spark.read.format("delta").load(path)
        print(f"\n{name}: OK | {df.count()} rows")
    except Exception as e:
        print(f"\n{name}: FAILED | {str(e)[:300]}")

spark.stop()
