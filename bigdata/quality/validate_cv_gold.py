
from pathlib import Path
import sys

import great_expectations as gx
from great_expectations.core import ExpectationSuite
from great_expectations.expectations import (
    ExpectTableRowCountToEqual,
    ExpectColumnValuesToNotBeNull,
    ExpectColumnValuesToBeUnique,
    ExpectColumnToExist,
)

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from delta import configure_spark_with_delta_pip


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_ROOT = PROJECT_ROOT / "data" / "lake" / "gold"

EXPECTED_ROWS = {
    "cv_overview": 1,
    "cv_skills": 64,
    "cv_by_format": 2,
    "cv_skill_distribution": 24,
}

EXPECTED_OVERVIEW = {
    "total_cvs": 100,
    "cvs_with_skills": 93,
    "cvs_without_skills": 7,
    "total_detected_skills": 759,
    "average_skills_per_cv": 7.59,
    "unique_skills": 64,
}

TABLE_RULES = {
    "cv_overview": {
        "required": [
            "total_cvs",
            "cvs_with_skills",
            "cvs_without_skills",
            "total_detected_skills",
            "average_skills_per_cv",
            "unique_skills",
            "generated_at",
        ],
        "unique": [],
    },
    "cv_skills": {
        "required": [
            "skill",
            "candidates_count",
            "candidate_percentage",
            "generated_at",
        ],
        "unique": ["skill"],
    },
    "cv_by_format": {
        "required": [
            "file_format",
            "cvs_count",
            "percentage",
            "generated_at",
        ],
        "unique": ["file_format"],
    },
    "cv_skill_distribution": {
        "required": [
            "skills_count",
            "cvs_count",
            "generated_at",
        ],
        "unique": ["skills_count"],
    },
}


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("SmartCV-CV-Gold-Quality-Validation")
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


def validate_with_gx(context, table_name, df):
    rules = TABLE_RULES[table_name]

    datasource = context.data_sources.add_spark(
        name=f"cv_gold_{table_name}_datasource",
        persist=False,
    )

    asset = datasource.add_dataframe_asset(
        name=f"cv_gold_{table_name}_asset"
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
        ExpectTableRowCountToEqual(
            value=EXPECTED_ROWS[table_name]
        )
    )

    for column_name in rules["required"]:
        suite.add_expectation(
            ExpectColumnToExist(column=column_name)
        )

        suite.add_expectation(
            ExpectColumnValuesToNotBeNull(column=column_name)
        )

    for column_name in rules["unique"]:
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
    missing_tables = [
        table_name
        for table_name in EXPECTED_ROWS
        if not (GOLD_ROOT / table_name).exists()
    ]

    if missing_tables:
        raise FileNotFoundError(
            f"Missing CV Gold tables: {missing_tables}"
        )

    spark = create_spark_session()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 70)
        print("SMART CV ANALYZER - CV GOLD DATA QUALITY")
        print("=" * 70)

        # Read all four CV Gold Delta tables.
        tables = {}

        for table_name in EXPECTED_ROWS:
            path = GOLD_ROOT / table_name

            tables[table_name] = (
                spark.read
                .format("delta")
                .load(str(path))
            )

            print(
                f"[OK] Loaded {table_name}: "
                f"{tables[table_name].count()} rows"
            )

        # Check schemas before running Great Expectations.
        for table_name, df in tables.items():
            required = set(TABLE_RULES[table_name]["required"])
            missing = sorted(required - set(df.columns))

            if missing:
                raise ValueError(
                    f"{table_name} is missing columns: {missing}"
                )

        context = gx.get_context(mode="ephemeral")

        # Great Expectations checks on all Gold tables.
        gx_results = {}

        for table_name, df in tables.items():
            gx_results[table_name] = validate_with_gx(
                context,
                table_name,
                df,
            )

        print("\n" + "=" * 70)
        print("CV GOLD BUSINESS AND AGGREGATION CHECKS")
        print("=" * 70)

        business_results = []

        # 1. Check exact overview metrics.
        overview = (
            tables["cv_overview"]
            .first()
            .asDict()
        )

        for metric, expected_value in EXPECTED_OVERVIEW.items():
            actual_value = overview[metric]

            if metric == "average_skills_per_cv":
                actual_value = round(float(actual_value), 2)
                passed = actual_value == expected_value
            else:
                actual_value = int(actual_value)
                passed = actual_value == expected_value

            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{metric}: {actual_value} "
                f"(expected: {expected_value})"
            )

            business_results.append(passed)

        # 2. Format distribution must cover all 100 CVs.
        format_total = (
            tables["cv_by_format"]
            .agg(F.sum("cvs_count").alias("total"))
            .first()["total"]
        )

        format_total = int(format_total or 0)
        passed = format_total == 100

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"Format distribution total: {format_total} "
            "(expected: 100)"
        )
        business_results.append(passed)

        # 3. Skill distribution must cover all 100 CVs.
        distribution_total = (
            tables["cv_skill_distribution"]
            .agg(F.sum("cvs_count").alias("total"))
            .first()["total"]
        )

        distribution_total = int(distribution_total or 0)
        passed = distribution_total == 100

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"Skill distribution total: {distribution_total} "
            "(expected: 100)"
        )
        business_results.append(passed)

        # 4. All aggregate counts must be positive.
        aggregate_rules = {
            "cv_skills": "candidates_count",
            "cv_by_format": "cvs_count",
            "cv_skill_distribution": "cvs_count",
        }

        for table_name, count_column in aggregate_rules.items():
            invalid_count = (
                tables[table_name]
                .filter(
                    F.col(count_column).isNull()
                    | (F.col(count_column) <= 0)
                )
                .count()
            )

            passed = invalid_count == 0

            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{table_name}: no null or non-positive "
                f"{count_column}"
            )
            business_results.append(passed)

        # 5. Percentages must be between 0 and 100.
        percentage_rules = {
            "cv_skills": "candidate_percentage",
            "cv_by_format": "percentage",
        }

        for table_name, percentage_column in percentage_rules.items():
            invalid_percentages = (
                tables[table_name]
                .filter(
                    F.col(percentage_column).isNull()
                    | (F.col(percentage_column) < 0)
                    | (F.col(percentage_column) > 100)
                )
                .count()
            )

            passed = invalid_percentages == 0

            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{table_name}: percentages between 0 and 100"
            )
            business_results.append(passed)

        # 6. Skill names must not be empty.
        invalid_skills = (
            tables["cv_skills"]
            .filter(
                F.col("skill").isNull()
                | (F.trim(F.col("skill")) == "")
            )
            .count()
        )

        passed = invalid_skills == 0

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            f"CV skills table has no empty skill names"
        )
        business_results.append(passed)

        # 7. Distribution must not contain negative skill counts.
        invalid_distribution = (
            tables["cv_skill_distribution"]
            .filter(
                F.col("skills_count").isNull()
                | (F.col("skills_count") < 0)
            )
            .count()
        )

        passed = invalid_distribution == 0

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            "Skill distribution has no negative skill counts"
        )
        business_results.append(passed)

        # Final report.
        all_gx_passed = all(gx_results.values())
        all_business_passed = all(business_results)
        overall_success = all_gx_passed and all_business_passed

        print("\n" + "=" * 70)
        print("FINAL CV GOLD VALIDATION REPORT")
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
                "\nSUCCESS: CV Gold data quality validation passed."
            )
            return 0

        print(
            "\nWARNING: Some CV Gold quality checks failed."
        )
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
