
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import ArrayType, StringType

from delta import configure_spark_with_delta_pip

from smart_cv_ml.extraction.skills import extract_skills
import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

BASE_DIR = Path(__file__).resolve().parents[2]

SILVER_PATH = str(
    BASE_DIR / "data" / "lake" / "silver" / "cvs"
)

ENRICHED_PATH = str(
    BASE_DIR / "data" / "lake" / "silver" / "cvs_enriched"
)

EXTRACTOR_VERSION = "1.0.0"


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("CV-Silver-Skills-Enrichment")
        .master("local[2]")
        .config("spark.pyspark.python", sys.executable)
        .config("spark.pyspark.driver.python", sys.executable)
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )

    return configure_spark_with_delta_pip(
        builder
    ).getOrCreate()


def main():

    if not Path(SILVER_PATH).exists():
        raise FileNotFoundError(
            f"CV Silver table not found: {SILVER_PATH}"
        )

    if Path(ENRICHED_PATH).exists():
        raise FileExistsError(
            "CV enriched table already exists. "
            f"Refusing to overwrite: {ENRICHED_PATH}"
        )

    spark = create_spark_session()

    try:
        print("\n=== CV SILVER ENRICHMENT ===")

        silver_df = (
            spark.read
            .format("delta")
            .load(SILVER_PATH)
        )

        silver_count = silver_df.count()

        print(f"Silver CV rows: {silver_count}")

        # Register the Python skill extractor as a Spark UDF.
        extract_skills_udf = F.udf(
            extract_skills,
            ArrayType(StringType())
        )

        # Enrich every CV with its detected skills.
        enriched_df = (
            silver_df
            .withColumn(
                "skills",
                extract_skills_udf(F.col("extracted_text"))
            )
            .withColumn(
                "skills_count",
                F.size(F.col("skills"))
            )
            .withColumn(
                "skills_extracted_at",
                F.current_timestamp()
            )
            .withColumn(
                "skills_extractor_version",
                F.lit(EXTRACTOR_VERSION)
            )
        )

        # Persist into a new Delta table without modifying Silver.
        (
            enriched_df.write
            .format("delta")
            .mode("errorifexists")
            .save(ENRICHED_PATH)
        )

        # Read back and validate the committed table.
        result_df = (
            spark.read
            .format("delta")
            .load(ENRICHED_PATH)
        )

        total_rows = result_df.count()

        distinct_ids = (
            result_df
            .select("cv_id")
            .distinct()
            .count()
        )

        invalid_rows = result_df.filter(
            F.col("cv_id").isNull()
            | (F.col("cv_id") == "")
            | F.col("extracted_text").isNull()
            | (F.trim(F.col("extracted_text")) == "")
            | F.col("skills").isNull()
            | F.col("skills_count").isNull()
        ).count()

        cvs_with_skills = result_df.filter(
            F.col("skills_count") > 0
        ).count()

        cvs_without_skills = result_df.filter(
            F.col("skills_count") == 0
        ).count()

        unique_skills = (
            result_df
            .select(F.explode("skills").alias("skill"))
            .select("skill")
            .distinct()
            .count()
        )

        print("\n=== ENRICHMENT QUALITY CHECKS ===")
        print(f"Original Silver rows: {silver_count}")
        print(f"Enriched rows: {total_rows}")
        print(f"Distinct CV IDs: {distinct_ids}")
        print(f"Invalid rows: {invalid_rows}")
        print(f"CVs with detected skills: {cvs_with_skills}")
        print(f"CVs without detected skills: {cvs_without_skills}")
        print(f"Unique detected skills: {unique_skills}")

        if (
            total_rows != silver_count
            or total_rows != distinct_ids
            or invalid_rows != 0
        ):
            raise RuntimeError(
                "CV enrichment validation failed."
            )

        print("\n=== TOP DETECTED SKILLS ===")

        (
            result_df
            .select(F.explode("skills").alias("skill"))
            .groupBy("skill")
            .count()
            .orderBy(F.desc("count"), F.asc("skill"))
            .show(20, truncate=False)
        )

        print("\nSUCCESS: CV enrichment Delta table created.")
        print(f"Location: {ENRICHED_PATH}")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
