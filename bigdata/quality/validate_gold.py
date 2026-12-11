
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
from pyspark.sql.functions import col, sum as spark_sum

from delta import configure_spark_with_delta_pip


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_ROOT = PROJECT_ROOT / "data" / "lake" / "gold"

EXPECTED = {
    "job_market_overview": 1,
    "job_market_by_country": 7,
    "job_market_by_category": 510,
    "job_market_by_language": 24,
    "job_market_by_seniority": 15,
    "job_market_by_month": 7,
}

EXPECTED_OVERVIEW = {
    "total_offers": 10006,
    "job_offers": 9420,
    "internship_offers": 585,
    "countries_count": 3,
    "categories_count": 510,
    "valid_posted_dates": 9905,
    "missing_or_invalid_dates": 101,
}

TABLE_RULES = {
    "job_market_overview": {
        "required": list(EXPECTED_OVERVIEW.keys()),
        "unique": [],
    },
    "job_market_by_country": {
        "required": ["country", "offer_type", "offers_count"],
        "unique": [],
    },
    "job_market_by_category": {
        "required": ["category", "offers_count"],
        "unique": ["category"],
    },
    "job_market_by_language": {
        "required": ["language", "offers_count"],
        "unique": ["language"],
    },
    "job_market_by_seniority": {
        "required": ["seniority", "offers_count"],
        "unique": ["seniority"],
    },
    "job_market_by_month": {
        "required": [
            "year",
            "month",
            "year_month",
            "offers_count",
            "job_offers",
            "internship_offers",
        ],
        "unique": ["year_month"],
    },
}


def validate_with_gx(context, spark, table_name, df):
    """Run Great Expectations checks on one Gold DataFrame."""

    rules = TABLE_RULES[table_name]

    datasource_name = f"gold_{table_name}_datasource"
    asset_name = f"gold_{table_name}_asset"

    datasource = context.data_sources.add_spark(
        name=datasource_name,
        persist=False,
    )

    asset = datasource.add_dataframe_asset(name=asset_name)

    batch_definition = asset.add_batch_definition_whole_dataframe(
        name=f"{table_name}_batch"
    )

    batch = batch_definition.get_batch(
        batch_parameters={"dataframe": df}
    )

    suite = ExpectationSuite(name=f"{table_name}_quality_suite")

    suite.add_expectation(
        ExpectTableRowCountToEqual(value=EXPECTED[table_name])
    )

    for column_name in rules["required"]:
        suite.add_expectation(
            ExpectColumnToExist(column=column_name)
        )

    # Required fields must not contain NULL.
    for column_name in rules["required"]:
        suite.add_expectation(
            ExpectColumnValuesToNotBeNull(column=column_name)
        )

    # Dimension keys must be unique where applicable.
    for column_name in rules["unique"]:
        suite.add_expectation(
            ExpectColumnValuesToBeUnique(column=column_name)
        )

    result = batch.validate(
        suite,
        result_format="SUMMARY",
    )

    print(f"\n--- {table_name} ---")

    for item in result.results:
        status = "PASS" if item.success else "FAIL"
        print(f"[{status}] {item.expectation_config.type}")

    print(f"Great Expectations success: {result.success}")

    return result.success


def get_sum(df, column_name):
    value = df.agg(
        spark_sum(col(column_name)).alias("total")
    ).first()["total"]

    return int(value or 0)


def main():
    missing_tables = [
        name for name in EXPECTED
        if not (GOLD_ROOT / name).exists()
    ]

    if missing_tables:
        raise FileNotFoundError(
            f"Missing Gold tables: {missing_tables}"
        )

    # Create Spark session with Delta Lake and Windows filesystem fix.
    builder = (
        SparkSession.builder
        .appName("SmartCV-GreatExpectations-Gold-Validation")
        .master("local[2]")
        .config(
            "spark.hadoop.fs.file.impl",
            "org.apache.hadoop.fs.RawLocalFileSystem"
        )
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        .config(
            "spark.sql.shuffle.partitions",
            "2"
        )
    )

    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 70)
        print("SMART CV ANALYZER - GOLD DATA QUALITY")
        print("=" * 70)

        # Read all six Gold Delta tables.
        tables = {}

        for table_name in EXPECTED:
            path = GOLD_ROOT / table_name
            tables[table_name] = (
                spark.read.format("delta").load(str(path))
            )

        context = gx.get_context(mode="ephemeral")

        # Run Great Expectations on every table.
        gx_results = {}

        for table_name, df in tables.items():
            gx_results[table_name] = validate_with_gx(
                context,
                spark,
                table_name,
                df,
            )

        # Additional business and aggregation checks.
        print("\n" + "=" * 70)
        print("BUSINESS AND AGGREGATION CHECKS")
        print("=" * 70)

        business_results = []

        # 1. Check the exact overview metrics.
        overview_row = (
            tables["job_market_overview"]
            .first()
            .asDict()
        )

        for metric, expected_value in EXPECTED_OVERVIEW.items():
            actual_value = int(overview_row[metric])
            passed = actual_value == expected_value

            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{metric}: {actual_value} "
                f"(expected: {expected_value})"
            )

            business_results.append(passed)

        # 2. Check aggregation totals.
        aggregation_expectations = {
            "job_market_by_country": 10006,
            "job_market_by_category": 10006,
            "job_market_by_language": 10006,
            "job_market_by_seniority": 10006,
            "job_market_by_month": 9905,
        }

        for table_name, expected_total in aggregation_expectations.items():
            actual_total = get_sum(
                tables[table_name],
                "offers_count",
            )

            passed = actual_total == expected_total

            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{table_name} total offers: {actual_total} "
                f"(expected: {expected_total})"
            )

            business_results.append(passed)

        # 3. All aggregate counts must be strictly positive.
        aggregate_tables = [
            "job_market_by_country",
            "job_market_by_category",
            "job_market_by_language",
            "job_market_by_seniority",
            "job_market_by_month",
        ]

        for table_name in aggregate_tables:
            invalid_count = (
                tables[table_name]
                .filter(
                    col("offers_count").isNull()
                    | (col("offers_count") <= 0)
                )
                .count()
            )

            passed = invalid_count == 0

            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{table_name}: no null or non-positive offers_count"
            )

            business_results.append(passed)

        # 4. Country + offer_type must form unique combinations.
        country_duplicates = (
            tables["job_market_by_country"]
            .groupBy("country", "offer_type")
            .count()
            .filter(col("count") > 1)
            .count()
        )

        passed = country_duplicates == 0

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            "Country + offer_type combinations are unique"
        )

        business_results.append(passed)

        # 5. Month values must be between 1 and 12.
        invalid_months = (
            tables["job_market_by_month"]
            .filter(
                col("month").isNull()
                | (col("month") < 1)
                | (col("month") > 12)
            )
            .count()
        )

        passed = invalid_months == 0

        print(
            f"[{'PASS' if passed else 'FAIL'}] "
            "Monthly values are between 1 and 12"
        )

        business_results.append(passed)

        # Final result.
        all_gx_passed = all(gx_results.values())
        all_business_passed = all(business_results)
        overall_success = all_gx_passed and all_business_passed

        print("\n" + "=" * 70)
        print("FINAL GOLD VALIDATION REPORT")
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
                "\nSUCCESS: Gold data quality validation passed."
            )
            return 0

        print(
            "\nWARNING: Some Gold data quality checks failed."
        )
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
