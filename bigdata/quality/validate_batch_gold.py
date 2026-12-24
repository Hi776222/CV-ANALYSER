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
GOLD_ROOT = PROJECT_ROOT / "data" / "lake" / "gold" / "jobs_batch"

EXPECTED_ROWS = {
    "job_market_overview": 1,
    "job_market_by_country": 6,
    "job_market_by_category": 510,
    "job_market_by_seniority": 14,
    "job_market_by_language": 24,
    "job_market_by_month": 7,
}

EXPECTED_OVERVIEW = {
    "total_offers": 10005,
    "job_offers": 9420,
    "internship_offers": 585,
    "countries_count": 3,
    "categories_count": 510,
    "valid_posted_dates": 9905,
    "missing_or_invalid_dates": 100,
}

TABLE_RULES = {
    "job_market_overview": {
        "required": list(EXPECTED_OVERVIEW),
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
            "year", "month", "year_month",
            "offers_count", "job_offers", "internship_offers",
        ],
        "unique": ["year_month"],
    },
}


def validate_with_gx(context, table_name, df):
    rules = TABLE_RULES[table_name]

    datasource = context.data_sources.add_spark(
        name=f"batch_{table_name}_datasource",
        persist=False,
    )
    asset = datasource.add_dataframe_asset(
        name=f"batch_{table_name}_asset"
    )
    batch_definition = asset.add_batch_definition_whole_dataframe(
        name=f"{table_name}_batch"
    )
    batch = batch_definition.get_batch(
        batch_parameters={"dataframe": df}
    )

    suite = ExpectationSuite(name=f"batch_{table_name}_quality_suite")
    suite.add_expectation(
        ExpectTableRowCountToEqual(value=EXPECTED_ROWS[table_name])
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

    result = batch.validate(suite, result_format="SUMMARY")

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
    missing = [
        name for name in EXPECTED_ROWS
        if not (GOLD_ROOT / name / "_delta_log").exists()
    ]
    if missing:
        raise FileNotFoundError(
            f"Missing Batch Gold Delta tables: {missing}"
        )

    builder = (
        SparkSession.builder
        .appName("SmartCV-Batch-Gold-Quality")
        .master("local[2]")
        .config(
            "spark.hadoop.fs.file.impl",
            "org.apache.hadoop.fs.RawLocalFileSystem",
        )
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension",
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
        .config("spark.sql.shuffle.partitions", "2")
    )

    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 70)
        print("SMART CV ANALYZER - BATCH GOLD DATA QUALITY")
        print("=" * 70)

        tables = {
            name: spark.read.format("delta").load(str(GOLD_ROOT / name))
            for name in EXPECTED_ROWS
        }

        context = gx.get_context(mode="ephemeral")
        gx_results = {
            name: validate_with_gx(context, name, df)
            for name, df in tables.items()
        }

        print("\n" + "=" * 70)
        print("BUSINESS AND AGGREGATION CHECKS")
        print("=" * 70)

        business_results = []

        overview = tables["job_market_overview"].first().asDict()
        for metric, expected in EXPECTED_OVERVIEW.items():
            actual = int(overview[metric])
            passed = actual == expected
            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{metric}: {actual} (expected: {expected})"
            )
            business_results.append(passed)

        aggregation_expectations = {
            "job_market_by_country": 10005,
            "job_market_by_category": 10005,
            "job_market_by_seniority": 10005,
            "job_market_by_language": 10005,
            "job_market_by_month": 9905,
        }

        for table_name, expected in aggregation_expectations.items():
            actual = get_sum(tables[table_name], "offers_count")
            passed = actual == expected
            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{table_name} total: {actual} (expected: {expected})"
            )
            business_results.append(passed)

        aggregate_tables = list(aggregation_expectations)
        for table_name in aggregate_tables:
            invalid = (
                tables[table_name]
                .filter(
                    col("offers_count").isNull()
                    | (col("offers_count") <= 0)
                )
                .count()
            )
            passed = invalid == 0
            print(
                f"[{'PASS' if passed else 'FAIL'}] "
                f"{table_name}: no null or non-positive offers_count"
            )
            business_results.append(passed)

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

        all_gx_passed = all(gx_results.values())
        all_business_passed = all(business_results)
        success = all_gx_passed and all_business_passed

        print("\n" + "=" * 70)
        print("FINAL BATCH GOLD VALIDATION REPORT")
        print("=" * 70)
        print(
            f"Great Expectations tables passed: "
            f"{sum(gx_results.values())}/{len(gx_results)}"
        )
        print(
            f"Business checks passed: "
            f"{sum(business_results)}/{len(business_results)}"
        )
        print(f"Overall success: {success}")

        if success:
            print("\nSUCCESS: Batch Gold data quality validation passed.")
            return 0

        print("\nWARNING: Some Batch Gold checks failed.")
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())

