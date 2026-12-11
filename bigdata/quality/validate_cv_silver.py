
from pathlib import Path
import sys

import great_expectations as gx
from great_expectations.core import ExpectationSuite
from great_expectations.expectations import (
    ExpectTableRowCountToEqual,
    ExpectColumnValuesToNotBeNull,
    ExpectColumnValuesToBeUnique,
    ExpectColumnToExist,
    ExpectColumnValuesToBeInSet,
)

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from delta import configure_spark_with_delta_pip


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SILVER_PATH = PROJECT_ROOT / "data" / "lake" / "silver" / "cvs"
ENRICHED_PATH = PROJECT_ROOT / "data" / "lake" / "silver" / "cvs_enriched"

EXPECTED_ROWS = 100


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("SmartCV-CV-Silver-Quality-Validation")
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


def validate_with_gx(context, table_name, df, required_columns, unique_columns):
    datasource = context.data_sources.add_spark(
        name=f"{table_name}_datasource",
        persist=False,
    )

    asset = datasource.add_dataframe_asset(
        name=f"{table_name}_asset"
    )

    batch_definition = asset.add_batch_definition_whole_dataframe(
        name=f"{table_name}_batch"
    )

    batch = batch_definition.get_batch(
        batch_parameters={"dataframe": df}
    )

    suite = ExpectationSuite(
        name=f"{table_name}_quality_suite"
    )

    suite.add_expectation(
        ExpectTableRowCountToEqual(value=EXPECTED_ROWS)
    )

    for column_name in required_columns:
        suite.add_expectation(
            ExpectColumnToExist(column=column_name)
        )
        suite.add_expectation(
            ExpectColumnValuesToNotBeNull(column=column_name)
        )

    for column_name in unique_columns:
        suite.add_expectation(
            ExpectColumnValuesToBeUnique(column=column_name)
        )

    result = batch.validate(
        suite,
        result_format="SUMMARY",
    )

    print(f"\n--- Great Expectations: {table_name} ---")

    for item in result.results:
        status = "PASS" if item.success else "FAIL"
        print(f"[{status}] {item.expectation_config.type}")

    print(f"Great Expectations success: {result.success}")

    return result.success


def main():
    for path in [SILVER_PATH, ENRICHED_PATH]:
        if not path.exists():
            raise FileNotFoundError(
                f"CV Delta table not found: {path}"
            )

    spark = create_spark_session()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 70)
        print("SMART CV ANALYZER - CV SILVER DATA QUALITY")
        print("=" * 70)

        silver_df = (
            spark.read.format("delta")
            .load(str(SILVER_PATH))
        )

        enriched_df = (
            spark.read.format("delta")
            .load(str(ENRICHED_PATH))
        )

        # Check schemas before running expectations.
        silver_required = [
            "cv_id",
            "file_name",
            "file_format",
            "extracted_text",
            "text_length",
            "extraction_status",
        ]

        enriched_required = [
            "cv_id",
            "extracted_text",
            "skills",
            "skills_count",
            "skills_extracted_at",
            "skills_extractor_version",
        ]

        for table_name, df, required in [
            ("CV Silver", silver_df, silver_required),
            ("CV Enriched", enriched_df, enriched_required),
        ]:
            missing = sorted(set(required) - set(df.columns))

            if missing:
                raise ValueError(
                    f"{table_name} is missing columns: {missing}"
                )

        print(f"CV Silver rows: {silver_df.count()}")
        print(f"CV Enriched rows: {enriched_df.count()}")

        # Temporary quality columns. Original Delta data is not modified.
        silver_quality = (
            silver_df
            .withColumn(
                "text_length_quality",
                F.when(
                    F.col("text_length") > 0,
                    "valid"
                ).otherwise("invalid")
            )
        )

        enriched_quality = (
            enriched_df
            .withColumn(
                "skills_count_quality",
                F.when(
                    F.col("skills_count") == F.size("skills"),
                    "valid"
                ).otherwise("invalid")
            )
            .withColumn(
                "skills_array_quality",
                F.when(
                    F.col("skills").isNotNull(),
                    "valid"
                ).otherwise("invalid")
            )
        )

        context = gx.get_context(mode="ephemeral")

        gx_results = {}

        # 1. Validate normalized CV Silver.
        gx_results["CV Silver"] = validate_with_gx(
            context,
            "cv_silver",
            silver_quality,
            [
                "cv_id",
                "file_name",
                "file_format",
                "extracted_text",
                "text_length",
                "extraction_status",
                "text_length_quality",
            ],
            ["cv_id"],
        )

        # 2. Validate enriched CV Silver.
        gx_results["CV Enriched"] = validate_with_gx(
            context,
            "cv_enriched",
            enriched_quality,
            [
                "cv_id",
                "extracted_text",
                "skills",
                "skills_count",
                "skills_extracted_at",
                "skills_extractor_version",
                "skills_count_quality",
                "skills_array_quality",
            ],
            ["cv_id"],
        )

        print("\n" + "=" * 70)
        print("CV SILVER BUSINESS CHECKS")
        print("=" * 70)

        business_results = []

        # Silver: all CV extractions must be successful.
        failed_extractions = (
            silver_df
            .filter(F.col("extraction_status") != "success")
            .count()
        )

        passed = failed_extractions == 0
        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"Failed extractions: {failed_extractions}"
        )
        business_results.append(passed)

        # Silver: extracted text must not be empty.
        invalid_text = (
            silver_df
            .filter(
                F.col("extracted_text").isNull()
                | (F.trim(F.col("extracted_text")) == "")
                | (F.col("text_length") <= 0)
            )
            .count()
        )

        passed = invalid_text == 0
        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"Invalid or empty extracted text: {invalid_text}"
        )
        business_results.append(passed)

        # Enriched: no missing or duplicate CV IDs.
        enriched_count = enriched_df.count()
        distinct_ids = enriched_df.select("cv_id").distinct().count()

        passed = (
            enriched_count == EXPECTED_ROWS
            and enriched_count == distinct_ids
        )

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"Enriched CV count and unique IDs: "
            f"{enriched_count}/{distinct_ids}"
        )
        business_results.append(passed)

        # Enriched: skills_count must equal the actual array size.
        invalid_skill_counts = (
            enriched_quality
            .filter(
                F.col("skills_count_quality") != "valid"
            )
            .count()
        )

        passed = invalid_skill_counts == 0
        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"Skills count matches skills array: "
            f"{invalid_skill_counts} invalid rows"
        )
        business_results.append(passed)

        # Enriched: calculate skill coverage.
        with_skills = enriched_df.filter(
            F.col("skills_count") > 0
        ).count()

        without_skills = enriched_df.filter(
            F.col("skills_count") == 0
        ).count()

        unique_skills = (
            enriched_df
            .select(F.explode("skills").alias("skill"))
            .filter(
                F.col("skill").isNotNull()
                & (F.trim(F.col("skill")) != "")
            )
            .select("skill")
            .distinct()
            .count()
        )

        print(f"\nCVs with skills: {with_skills}")
        print(f"CVs without skills: {without_skills}")
        print(f"Unique detected skills: {unique_skills}")

        passed = (
            with_skills == 93
            and without_skills == 7
            and with_skills + without_skills == EXPECTED_ROWS
            and unique_skills == 64
        )

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            "CV skill coverage and unique skills"
        )
        business_results.append(passed)

        # Final result.
        all_gx_passed = all(gx_results.values())
        all_business_passed = all(business_results)
        overall_success = all_gx_passed and all_business_passed

        print("\n" + "=" * 70)
        print("FINAL CV SILVER VALIDATION REPORT")
        print("=" * 70)

        print(
            f"Great Expectations tables passed: "
            f"{sum(gx_results.values())}/{len(gx_results)}"
        )

        print(
            f"Business checks passed: "
            f"{sum(business_results)}/{len(business_results)}"
        )

        print(f"Overall success: {overall_success}")

        if overall_success:
            print(
                "\nSUCCESS: CV Silver data quality validation passed."
            )
            return 0

        print(
            "\nWARNING: Some CV Silver quality checks failed."
        )
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
