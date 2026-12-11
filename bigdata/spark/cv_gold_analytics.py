
from pathlib import Path
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from delta import configure_spark_with_delta_pip


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SILVER_PATH = PROJECT_ROOT / "data" / "lake" / "silver" / "cvs_enriched"
GOLD_PATH = PROJECT_ROOT / "data" / "lake" / "gold"

GOLD_TABLES = {
    "cv_overview": GOLD_PATH / "cv_overview",
    "cv_skills": GOLD_PATH / "cv_skills",
    "cv_by_format": GOLD_PATH / "cv_by_format",
    "cv_skill_distribution": GOLD_PATH / "cv_skill_distribution",
}


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("SmartCV-CV-Gold-Analytics")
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


def load_silver_cvs(spark):
    print("\n=== LOADING ENRICHED CV SILVER TABLE ===")

    if not SILVER_PATH.exists():
        raise FileNotFoundError(
            f"CV Silver table not found: {SILVER_PATH}"
        )

    df = (
        spark.read
        .format("delta")
        .load(str(SILVER_PATH))
    )

    required_columns = {
        "cv_id",
        "file_format",
        "skills",
        "skills_count",
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    total = df.count()

    if total == 0:
        raise ValueError("CV Silver table is empty.")

    print(f"[OK] Loaded CV Silver rows: {total}")
    print(f"[OK] Columns: {df.columns}")

    return df


def prepare_cv_data(df):
    return df.withColumn(
        "file_format",
        F.upper(F.coalesce(F.col("file_format"), F.lit("UNKNOWN")))
    ).withColumn(
        "skills_count",
        F.coalesce(F.col("skills_count"), F.lit(0))
    )


def build_cv_overview(df):
    print("\n=== BUILDING CV OVERVIEW ===")

    exploded = (
        df.select(F.explode_outer("skills").alias("skill"))
        .filter(
            F.col("skill").isNotNull()
            & (F.trim(F.col("skill")) != "")
        )
    )

    unique_skills = (
        exploded.select(F.lower(F.trim("skill")).alias("skill"))
        .distinct()
        .count()
    )

    return df.agg(
        F.countDistinct("cv_id").alias("total_cvs"),
        F.countDistinct(
            F.when(F.col("skills_count") > 0, F.col("cv_id"))
        ).alias("cvs_with_skills"),
        F.countDistinct(
            F.when(F.col("skills_count") == 0, F.col("cv_id"))
        ).alias("cvs_without_skills"),
        F.sum("skills_count").alias("total_detected_skills"),
        F.round(F.avg("skills_count"), 2).alias("average_skills_per_cv"),
    ).withColumn(
        "unique_skills",
        F.lit(unique_skills)
    ).withColumn(
        "generated_at",
        F.current_timestamp()
    )


def build_cv_skills(df):
    print("\n=== BUILDING CV SKILLS ANALYTICS ===")

    exploded = (
        df.select(
            "cv_id",
            F.explode_outer("skills").alias("skill")
        )
        .filter(
            F.col("skill").isNotNull()
            & (F.trim(F.col("skill")) != "")
        )
        .withColumn("skill", F.trim("skill"))
    )

    total_cvs = df.select("cv_id").distinct().count()

    return (
        exploded.groupBy("skill")
        .agg(
            F.countDistinct("cv_id").alias("candidates_count")
        )
        .withColumn(
            "candidate_percentage",
            F.round(
                F.col("candidates_count") * 100.0 / F.lit(total_cvs),
                2
            )
        )
        .withColumn("generated_at", F.current_timestamp())
        .orderBy(F.desc("candidates_count"), F.asc("skill"))
    )


def build_cv_by_format(df):
    print("\n=== BUILDING CV FORMAT ANALYTICS ===")

    total_cvs = df.select("cv_id").distinct().count()

    return (
        df.groupBy("file_format")
        .agg(
            F.countDistinct("cv_id").alias("cvs_count")
        )
        .withColumn(
            "percentage",
            F.round(
                F.col("cvs_count") * 100.0 / F.lit(total_cvs),
                2
            )
        )
        .withColumn("generated_at", F.current_timestamp())
        .orderBy(F.desc("cvs_count"))
    )


def build_cv_skill_distribution(df):
    print("\n=== BUILDING CV SKILL DISTRIBUTION ===")

    return (
        df.groupBy("skills_count")
        .agg(
            F.countDistinct("cv_id").alias("cvs_count")
        )
        .withColumn("generated_at", F.current_timestamp())
        .orderBy("skills_count")
    )


def write_gold_table(df, table_name, path):
    print(f"\nWriting Gold table: {table_name}")

    (
        df.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(str(path))
    )

    print(f"[OK] Saved: {path}")
    print(f"[OK] Rows: {df.count()}")


def validate_gold_tables(spark, source_count):
    print("\n" + "=" * 65)
    print("CV GOLD VALIDATION")
    print("=" * 65)

    results = {}

    for table_name, path in GOLD_TABLES.items():
        df = spark.read.format("delta").load(str(path))
        count = df.count()

        print(
            f"[OK] {table_name} | "
            f"Rows: {count} | Columns: {len(df.columns)}"
        )

        results[table_name] = df

    overview = results["cv_overview"].first()

    checks = {
        "Total CVs": int(overview["total_cvs"]) == source_count,
        "CVs with skills": (
            int(overview["cvs_with_skills"])
            + int(overview["cvs_without_skills"])
            == source_count
        ),
        "Format totals": (
            results["cv_by_format"]
            .agg(F.sum("cvs_count"))
            .first()[0] == source_count
        ),
        "Skill distribution totals": (
            results["cv_skill_distribution"]
            .agg(F.sum("cvs_count"))
            .first()[0] == source_count
        ),
        "Skills table not empty": (
            results["cv_skills"].count() > 0
        ),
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
        print("SMART CV ANALYZER - CV GOLD ANALYTICS")
        print("=" * 65)

        silver_df = prepare_cv_data(load_silver_cvs(spark))
        source_count = silver_df.select("cv_id").distinct().count()

        overview_df = build_cv_overview(silver_df)
        skills_df = build_cv_skills(silver_df)
        format_df = build_cv_by_format(silver_df)
        distribution_df = build_cv_skill_distribution(silver_df)

        write_gold_table(
            overview_df,
            "cv_overview",
            GOLD_TABLES["cv_overview"]
        )

        write_gold_table(
            skills_df,
            "cv_skills",
            GOLD_TABLES["cv_skills"]
        )

        write_gold_table(
            format_df,
            "cv_by_format",
            GOLD_TABLES["cv_by_format"]
        )

        write_gold_table(
            distribution_df,
            "cv_skill_distribution",
            GOLD_TABLES["cv_skill_distribution"]
        )

        success = validate_gold_tables(spark, source_count)

        print("\n" + "=" * 65)

        if success:
            print("SUCCESS: CV Gold Analytics created and validated.")
            return 0

        print("WARNING: Some CV Gold validations failed.")
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
