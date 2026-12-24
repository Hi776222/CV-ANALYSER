
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col
from delta import configure_spark_with_delta_pip


ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "data" / "lake" / "gold" / "job_postings_streaming"

builder = (
    SparkSession.builder
    .appName("SmartCV-Streaming-Gold-Validation")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.sql.shuffle.partitions", "2")
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()
spark.sparkContext.setLogLevel("WARN")

try:
    print("\n========== STREAMING GOLD VALIDATION ==========")

    required_paths = [
        GOLD / "overview",
        GOLD / "by_date",
        GOLD / "by_title",
    ]

    for path in required_paths:
        if not path.exists():
            raise FileNotFoundError(f"Missing Gold table: {path}")

    overview = spark.read.format("delta").load(str(GOLD / "overview"))
    by_date = spark.read.format("delta").load(str(GOLD / "by_date"))
    by_title = spark.read.format("delta").load(str(GOLD / "by_title"))

    required_columns = {
        "overview": {"total_offers", "distinct_jobs"},
        "by_date": {"offer_date", "total_offers"},
        "by_title": {"title", "total_offers"},
    }

    for name, dataframe in [
        ("overview", overview),
        ("by_date", by_date),
        ("by_title", by_title),
    ]:
        missing = required_columns[name] - set(dataframe.columns)
        if missing:
            raise ValueError(f"{name}: missing columns {sorted(missing)}")

    overview_count = overview.count()
    date_count = by_date.count()
    title_count = by_title.count()

    if overview_count != 1:
        raise ValueError(
            f"Overview must contain exactly one row; found {overview_count}"
        )

    row = overview.first()
    total_offers = row["total_offers"]
    distinct_jobs = row["distinct_jobs"]

    null_dates = by_date.filter(col("offer_date").isNull()).count()
    invalid_date_counts = by_date.filter(
        col("total_offers").isNull() | (col("total_offers") <= 0)
    ).count()

    null_titles = by_title.filter(
        col("title").isNull() | (col("title") == "")
    ).count()

    invalid_title_counts = by_title.filter(
        col("total_offers").isNull() | (col("total_offers") <= 0)
    ).count()

    checks = {
        "OVERVIEW HAS ONE ROW": overview_count == 1,
        "TOTAL OFFERS IS POSITIVE": total_offers is not None and total_offers > 0,
        "DISTINCT JOBS IS POSITIVE": distinct_jobs is not None and distinct_jobs > 0,
        "DISTINCT JOBS <= TOTAL OFFERS": (
            total_offers is not None
            and distinct_jobs is not None
            and distinct_jobs <= total_offers
        ),
        "BY DATE IS NOT EMPTY": date_count > 0,
        "NO NULL DATES": null_dates == 0,
        "NO INVALID DATE COUNTS": invalid_date_counts == 0,
        "BY TITLE IS NOT EMPTY": title_count > 0,
        "NO NULL OR EMPTY TITLES": null_titles == 0,
        "NO INVALID TITLE COUNTS": invalid_title_counts == 0,
    }

    print(f"\nTOTAL OFFERS: {total_offers}")
    print(f"DISTINCT JOBS: {distinct_jobs}")
    print(f"BY DATE ROWS: {date_count}")
    print(f"BY TITLE ROWS: {title_count}")

    print("\n========== CHECK RESULTS ==========")

    for name, passed in checks.items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")

    if not all(checks.values()):
        raise ValueError("One or more Gold validation checks failed.")

    print("\nSTREAMING GOLD VALIDATION: SUCCESS")

finally:
    spark.stop()
