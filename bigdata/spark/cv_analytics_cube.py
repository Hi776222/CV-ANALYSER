
from pathlib import Path
import sys

from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_PATH = PROJECT_ROOT / "data" / "lake" / "gold"

CV_GOLD_TABLES = {
    "cv_overview": "cv_overview",
    "cv_skills": "cv_skills",
    "cv_by_format": "cv_by_format",
    "cv_skill_distribution": "cv_skill_distribution",
}


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("SmartCV-CV-Analytics-Cube")
        .master("local[2]")
        .config("spark.pyspark.python", sys.executable)
        .config("spark.pyspark.driver.python", sys.executable)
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
    print("\n=== LOADING CV GOLD TABLES ===")

    for view_name, folder_name in CV_GOLD_TABLES.items():
        table_path = GOLD_PATH / folder_name

        if not table_path.exists():
            raise FileNotFoundError(
                f"CV Gold table not found: {table_path}"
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
    queries = {
        "vw_cv_overview": """
            SELECT
                total_cvs,
                cvs_with_skills,
                cvs_without_skills,
                total_detected_skills,
                average_skills_per_cv,
                unique_skills
            FROM cv_overview
        """,

        "vw_top_candidate_skills": """
            SELECT
                skill,
                candidates_count,
                candidate_percentage
            FROM cv_skills
            ORDER BY candidates_count DESC, skill
        """,

        "vw_cv_formats": """
            SELECT
                file_format,
                cvs_count,
                percentage
            FROM cv_by_format
            ORDER BY cvs_count DESC
        """,

        "vw_cv_skill_distribution": """
            SELECT
                skills_count,
                cvs_count
            FROM cv_skill_distribution
            ORDER BY skills_count
        """,

        "vw_candidate_skill_coverage": """
            SELECT
                skill,
                candidates_count,
                candidate_percentage
            FROM cv_skills
            WHERE candidates_count >= 5
            ORDER BY candidate_percentage DESC
        """
    }

    print("\n=== CREATING CV ANALYTICS SQL VIEWS ===")

    for view_name, query in queries.items():
        spark.sql(
            f"CREATE OR REPLACE TEMP VIEW {view_name} AS {query}"
        )
        print(f"[OK] Created SQL view: {view_name}")


def run_analytics_checks(spark):
    print("\n" + "=" * 65)
    print("1. GENERAL CV OVERVIEW")
    print("=" * 65)

    spark.sql("SELECT * FROM vw_cv_overview").show(truncate=False)

    print("\n" + "=" * 65)
    print("2. TOP 10 CANDIDATE SKILLS")
    print("=" * 65)

    spark.sql("""
        SELECT *
        FROM vw_top_candidate_skills
        LIMIT 10
    """).show(truncate=False)

    print("\n" + "=" * 65)
    print("3. CV FORMATS")
    print("=" * 65)

    spark.sql("SELECT * FROM vw_cv_formats").show(truncate=False)

    print("\n" + "=" * 65)
    print("4. CV SKILL DISTRIBUTION")
    print("=" * 65)

    spark.sql("""
        SELECT *
        FROM vw_cv_skill_distribution
    """).show(30, truncate=False)

    print("\n" + "=" * 65)
    print("5. MOST COMMON SKILLS (MINIMUM 5 CVs)")
    print("=" * 65)

    spark.sql("""
        SELECT *
        FROM vw_candidate_skill_coverage
        LIMIT 20
    """).show(truncate=False)


def validate_analytics_views(spark):
    print("\n" + "=" * 65)
    print("CV ANALYTICS CUBE VALIDATION")
    print("=" * 65)

    checks = {
        "Overview has one row": (
            spark.sql("SELECT COUNT(*) FROM vw_cv_overview").first()[0] == 1
        ),
        "Total CVs equal 100": (
            spark.sql(
                "SELECT total_cvs FROM vw_cv_overview"
            ).first()[0] == 100
        ),
        "Skills view has 64 rows": (
            spark.sql(
                "SELECT COUNT(*) FROM vw_top_candidate_skills"
            ).first()[0] == 64
        ),
        "Format distribution equals 100": (
            spark.sql(
                "SELECT SUM(cvs_count) FROM vw_cv_formats"
            ).first()[0] == 100
        ),
        "Skill distribution equals 100": (
            spark.sql(
                "SELECT SUM(cvs_count) FROM vw_cv_skill_distribution"
            ).first()[0] == 100
        ),
        "Candidate skill coverage is not empty": (
            spark.sql(
                "SELECT COUNT(*) FROM vw_candidate_skill_coverage"
            ).first()[0] > 0
        )
    }

    all_passed = True

    for name, passed in checks.items():
        print(f"[{'PASS' if passed else 'FAIL'}] {name}")
        if not passed:
            all_passed = False

    return all_passed


def main():
    spark = create_spark_session()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 65)
        print("SMART CV ANALYZER - CV SPARK SQL ANALYTICS CUBE")
        print("=" * 65)

        load_gold_views(spark)
        create_analytics_views(spark)
        run_analytics_checks(spark)

        success = validate_analytics_views(spark)

        print("\n" + "=" * 65)

        if success:
            print("SUCCESS: CV Analytics Cube validated.")
            return 0

        print("WARNING: CV Analytics Cube validation failed.")
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
