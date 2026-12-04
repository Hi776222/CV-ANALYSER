
from pathlib import Path
import sys

from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_PATH = PROJECT_ROOT / "data" / "lake" / "gold"

GOLD_TABLES = {
    "job_market_overview": "job_market_overview",
    "job_market_by_country": "job_market_by_country",
    "job_market_by_category": "job_market_by_category",
    "job_market_by_seniority": "job_market_by_seniority",
    "job_market_by_language": "job_market_by_language",
    "job_market_by_month": "job_market_by_month",
}


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("SmartCV-Analytics-Cube")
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
    """Load Gold Delta tables and register temporary SQL views."""

    print("\n=== LOADING GOLD DELTA TABLES ===")

    for view_name, folder_name in GOLD_TABLES.items():
        table_path = GOLD_PATH / folder_name

        if not table_path.exists():
            raise FileNotFoundError(
                f"Gold table not found: {table_path}"
            )

        df = (
            spark.read
            .format("delta")
            .load(str(table_path))
        )

        df.createOrReplaceTempView(view_name)

        print(
            f"[OK] {view_name} | "
            f"Rows: {df.count()} | "
            f"Columns: {len(df.columns)}"
        )


def create_analytics_views(spark):
    """Create analytical SQL views over Gold tables."""

    queries = {
        "vw_job_market_overview": """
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

        "vw_offers_by_country": """
            SELECT
                country,
                offer_type,
                SUM(offers_count) AS total_offers
            FROM job_market_by_country
            GROUP BY country, offer_type
            ORDER BY country, offer_type
        """,

        "vw_top_categories": """
            SELECT
                category,
                offers_count
            FROM job_market_by_category
            ORDER BY offers_count DESC
        """,

        "vw_offers_by_seniority": """
            SELECT
                seniority,
                offers_count
            FROM job_market_by_seniority
            ORDER BY offers_count DESC
        """,

        "vw_offers_by_language": """
            SELECT
                language,
                offers_count
            FROM job_market_by_language
            ORDER BY offers_count DESC
        """,

        "vw_monthly_trends": """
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

    print("\n=== CREATING ANALYTICS SQL VIEWS ===")

    for view_name, query in queries.items():
        spark.sql(
            f"CREATE OR REPLACE TEMP VIEW {view_name} AS {query}"
        )

        print(f"[OK] Created SQL view: {view_name}")


def run_analytics_checks(spark):
    """Execute sample analytical queries."""

    print("\n" + "=" * 70)
    print("1. GENERAL JOB MARKET OVERVIEW")
    print("=" * 70)

    spark.sql("""
        SELECT *
        FROM vw_job_market_overview
    """).show(truncate=False)

    print("\n" + "=" * 70)
    print("2. OFFERS BY COUNTRY AND TYPE")
    print("=" * 70)

    spark.sql("""
        SELECT *
        FROM vw_offers_by_country
    """).show(50, truncate=False)

    print("\n" + "=" * 70)
    print("3. TOP 10 JOB CATEGORIES")
    print("=" * 70)

    spark.sql("""
        SELECT *
        FROM vw_top_categories
        LIMIT 10
    """).show(truncate=False)

    print("\n" + "=" * 70)
    print("4. OFFERS BY SENIORITY")
    print("=" * 70)

    spark.sql("""
        SELECT *
        FROM vw_offers_by_seniority
    """).show(20, truncate=False)

    print("\n" + "=" * 70)
    print("5. OFFERS BY LANGUAGE")
    print("=" * 70)

    spark.sql("""
        SELECT *
        FROM vw_offers_by_language
        LIMIT 15
    """).show(truncate=False)

    print("\n" + "=" * 70)
    print("6. MONTHLY JOB MARKET TRENDS")
    print("=" * 70)

    spark.sql("""
        SELECT *
        FROM vw_monthly_trends
    """).show(20, truncate=False)


def validate_analytics_views(spark):
    """Check that SQL views return consistent totals."""

    print("\n" + "=" * 70)
    print("ANALYTICS CUBE VALIDATION")
    print("=" * 70)

    checks = {
        "vw_offers_by_country": 10006,
        "vw_top_categories": 10006,
        "vw_offers_by_seniority": 10006,
        "vw_offers_by_language": 10006,
        "vw_monthly_trends": 9905,
    }

    all_passed = True

    for view_name, expected_total in checks.items():
        actual_total = spark.sql(
            f"SELECT SUM("
            f"{'offers_count' if view_name != 'vw_offers_by_country' else 'total_offers'}"
            f") AS total FROM {view_name}"
        ).first()["total"]

        actual_total = int(actual_total or 0)
        passed = actual_total == expected_total

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"{view_name}: {actual_total} "
            f"(expected: {expected_total})"
        )

        if not passed:
            all_passed = False

    return all_passed


def main():
    spark = create_spark_session()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 70)
        print("SMART CV ANALYZER - SPARK SQL ANALYTICS CUBE")
        print("=" * 70)

        load_gold_views(spark)
        create_analytics_views(spark)
        run_analytics_checks(spark)

        success = validate_analytics_views(spark)

        print("\n" + "=" * 70)

        if success:
            print("SUCCESS: Spark SQL Analytics Cube validated.")
            return 0

        print("WARNING: Analytics Cube validation failed.")
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
