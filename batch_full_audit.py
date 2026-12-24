from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip

builder = (
    SparkSession.builder
    .appName("BatchFullAudit")
    .master("local[2]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
)
spark = configure_spark_with_delta_pip(builder).getOrCreate()

tests = {
    "JOBS_BATCH_SOURCE": ("csv", "data/staging/batch/jobs/jobs_clean.csv"),
    "CV_BATCH_SOURCE": ("csv", "data/staging/batch/cvs/cv_text_clean.csv"),
    "JOBS_BATCH_BRONZE": ("delta", "data/lake/bronze/job_postings_batch"),
    "CV_BATCH_BRONZE": ("delta", "data/lake/bronze/cvs"),
    "CV_BATCH_SILVER": ("delta", "data/lake/silver/cvs"),
    "CV_BATCH_ENRICHED": ("delta", "data/lake/silver/cvs_enriched"),
    "CV_GOLD_OVERVIEW": ("delta", "data/lake/gold/cv_overview"),
    "CV_GOLD_SKILLS": ("delta", "data/lake/gold/cv_skills"),
    "JOBS_GOLD_OVERVIEW": ("delta", "data/lake/gold/job_market_overview"),
    "JOBS_GOLD_COUNTRY": ("delta", "data/lake/gold/job_market_by_country"),
    "JOBS_GOLD_CATEGORY": ("delta", "data/lake/gold/job_market_by_category"),
    "JOBS_GOLD_MONTH": ("delta", "data/lake/gold/job_market_by_month"),
}

passed = 0
failed = 0

print("\n========== BATCH DATA AUDIT ==========\n")

for name, (kind, path) in tests.items():
    try:
        if kind == "csv":
            if not Path(path).is_file():
                raise FileNotFoundError(path)
            df = spark.read.option("header", True).option("inferSchema", True).csv(path)
        else:
            if not Path(path).exists():
                raise FileNotFoundError(path)
            df = spark.read.format("delta").load(path)

        count = df.count()
        if count == 0:
            raise ValueError("Dataset is empty")

        print(f"[OK] {name}: {count} rows")
        passed += 1

    except Exception as e:
        print(f"[FAILED] {name}: {str(e).splitlines()[0][:220]}")
        failed += 1

print("\n========== SUMMARY ==========")
print(f"PASSED: {passed}")
print(f"FAILED: {failed}")
print(f"TOTAL:  {passed + failed}")

spark.stop()
