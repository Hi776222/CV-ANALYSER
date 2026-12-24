from pathlib import Path
import sys

from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_PATH = PROJECT_ROOT / "data" / "lake" / "gold" / "jobs_batch"

GOLD_TABLES = [
    "job_market_overview",
    "job_market_by_country",
    "job_market_by_category",
    "job_market_by_seniority",
    "job_market_by_language",
    "job_market_by_month",
]


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("SmartCV-Batch-Analytics-Cube")
        .master("local[2]")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        .config("spark.sql.shuffle.partitions", "2")
    )

    return configure_spark_with_delta_pip(builder).getOrCreate()


def load_gold_views(spark):
    print("\n=== LOADING BATCH GOLD DELTA TABLES ===")

    for table_name in GOLD_TABLES:
        table_path = GOLD_PATH / table_name

        if not table_path.exists():
            raise FileNotFoundError(
                f"Batch Gold table not found: {table_path}"
            )

        df = (
            spark.read
            .format("delta")
            .load(str(table_path))
        )

        df.createOrReplaceTempView(table_name)

        print(
            f"[OK] {table_name} | "
            f"Rows: {df.count()} | "
            f"Columns: {len(df.columns)}"
        )


def create_analytics_views(spark):
    queries = {
        "vw_batch_job_market_overview": """
            SELECT
                total_offers,
                job_offers,
                internship_offers,
                countries_count,
                categories_count,
                valid_posted_dates,
                missing_or_invalid_dates
            FROM job_market_overview
        """,

        "vw_batch_offers_by_country": """
            SELECT
                country,
                offer_type,
                offers_count
            FROM job_market_by_country
            ORDER BY country, offer_type
        """,

        "vw_batch_top_categories": """
            SELECT category, offers_count
            FROM job_market_by_category
            ORDER BY offers_count DESC
        """,

        "vw_batch_offers_by_seniority": """
            SELECT seniority, offers_count
            FROM job_market_by_seniority
            ORDER BY offers_count DESC
        """,

        "vw_batch_offers_by_language": """
            SELECT language, offers_count
            FROM job_market_by_language
            ORDER BY offers_count DESC
        """,

        "vw_batch_monthly_trends": """
            SELECT
                year,
                month,
                year_month,
                offers_count,
                job_offers,
                internship_offers
            FROM job_market_by_month
            ORDER BY year, month
        """,
    }

    print("\n=== CREATING BATCH ANALYTICS SQL VIEWS ===")

    for view_name, query in queries.items():
        spark.sql(
            f"CREATE OR REPLACE TEMP VIEW {view_name} AS {query}"
        )
        print(f"[OK] Created SQL view: {view_name}")


def run_analytics_queries(spark):
    reports = [
        (
            "1. GENERAL BATCH JOB MARKET OVERVIEW",
            "SELECT * FROM vw_batch_job_market_overview"
        ),
        (
            "2. OFFERS BY COUNTRY AND TYPE",
            "SELECT * FROM vw_batch_offers_by_country"
        ),
        (
            "3. TOP 10 JOB CATEGORIES",
            "SELECT * FROM vw_batch_top_categories LIMIT 10"
        ),
        (
            "4. OFFERS BY SENIORITY",
            "SELECT * FROM vw_batch_offers_by_seniority"
        ),
        (
            "5. OFFERS BY LANGUAGE",
            "SELECT * FROM vw_batch_offers_by_language LIMIT 15"
        ),
        (
            "6. MONTHLY JOB MARKET TRENDS",
            "SELECT * FROM vw_batch_monthly_trends"
        ),
    ]

    for title, query in reports:
        print("\n" + "=" * 70)
        print(title)
        print("=" * 70)
        spark.sql(query).show(50, truncate=False)


def validate_analytics_views(spark):
    print("\n" + "=" * 70)
    print("BATCH ANALYTICS CUBE VALIDATION")
    print("=" * 70)

    overview = spark.sql(
        "SELECT * FROM vw_batch_job_market_overview"
    ).first()

    expected_total = int(overview["total_offers"])
    expected_monthly = int(overview["valid_posted_dates"])

    checks = {
        "vw_batch_offers_by_country": (
            "SELECT SUM(offers_count) AS total "
            "FROM vw_batch_offers_by_country",
            expected_total
        ),
        "vw_batch_top_categories": (
            "SELECT SUM(offers_count) AS total "
            "FROM vw_batch_top_categories",
            expected_total
        ),
        "vw_batch_offers_by_seniority": (
            "SELECT SUM(offers_count) AS total "
            "FROM vw_batch_offers_by_seniority",
            expected_total
        ),
        "vw_batch_offers_by_language": (
            "SELECT SUM(offers_count) AS total "
            "FROM vw_batch_offers_by_language",
            expected_total
        ),
        "vw_batch_monthly_trends": (
            "SELECT SUM(offers_count) AS total "
            "FROM vw_batch_monthly_trends",
            expected_monthly
        ),
    }

    all_passed = True

    print(
        f"Expected total offers: {expected_total}\n"
        f"Expected offers with valid dates: {expected_monthly}"
    )

    for view_name, (query, expected) in checks.items():
        result = spark.sql(query).first()
        actual = int(result["total"] or 0)
        passed = actual == expected

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"{view_name}: {actual} (expected: {expected})"
        )

        if not passed:
            all_passed = False

    expected_missing_dates = int(
        overview["missing_or_invalid_dates"]
    )
    date_total = expected_monthly + expected_missing_dates
    date_check = date_total == expected_total

    print(
        f"[{'PASS' if date_check else 'FAIL'}] "
        f"valid + missing dates: {date_total} "
        f"(expected: {expected_total})"
    )

    if not date_check:
        all_passed = False

    return all_passed


def main():
    if not GOLD_PATH.exists():
        raise FileNotFoundError(
            f"Batch Gold directory not found: {GOLD_PATH}"
        )

    spark = create_spark_session()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 70)
        print("SMART CV ANALYZER - BATCH SPARK SQL ANALYTICS CUBE")
        print("=" * 70)
        print(f"Batch Gold source: {GOLD_PATH}")

        load_gold_views(spark)
        create_analytics_views(spark)
        run_analytics_queries(spark)

        success = validate_analytics_views(spark)

        print("\n" + "=" * 70)

        if success:
            print("SUCCESS: Batch Spark SQL Analytics Cube validated.")
            return 0

        print("FAILURE: Batch Analytics Cube validation failed.")
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
