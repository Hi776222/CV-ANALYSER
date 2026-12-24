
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
    ExpectColumnProportionOfNonNullValuesToBeBetween,
)

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    coalesce,
    lit,
    when,
    to_timestamp,
)



PROJECT_ROOT = Path(__file__).resolve().parents[2]
SILVER_PATH = PROJECT_ROOT / "data" / "lake" / "silver" / "job_postings"
EXPECTED_ROWS = 10006


def main():
    if not SILVER_PATH.exists():
        raise FileNotFoundError(
            f"Silver Delta table not found: {SILVER_PATH}"
        )

    builder = (
        SparkSession.builder
        .appName("SmartCV-GreatExpectations-Silver-Validation")
        .master("local[2]")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        # Windows Hadoop checksum workaround.
        # Read-only validation; does not modify Delta data.
        .config(
            "spark.hadoop.fs.file.impl",
            "org.apache.hadoop.fs.RawLocalFileSystem"
        )
    )

    jars = [
        PROJECT_ROOT / "bigdata" / "jars" / "delta-spark_2.12-3.2.1.jar",
        PROJECT_ROOT / "bigdata" / "jars" / "delta-storage-3.2.1.jar",
    ]
    missing = [str(jar) for jar in jars if not jar.exists()]
    if missing:
        raise FileNotFoundError(f"Missing Delta JAR files: {missing}")

    builder = builder.config(
        "spark.jars",
        ",".join(str(jar) for jar in jars)
    )
    spark = builder.getOrCreate()

    spark.sparkContext.setLogLevel("ERROR")

    try:
        print("=" * 65)
        print("SMART CV ANALYZER - SILVER DATA QUALITY")
        print("=" * 65)

        silver_df = (
            spark.read
            .format("delta")
            .load(str(SILVER_PATH))
        )

        print(f"Silver table: {SILVER_PATH}")
        print(f"Columns detected: {len(silver_df.columns)}")

        # Temporary quality columns.
        # The original Silver Delta table remains unchanged.
        quality_df = (
            silver_df
            .withColumn(
                "posted_at_parsed",
                coalesce(
                    to_timestamp(col("posted_at")),
                    to_timestamp(col("posted_at"), "yyyy-MM-dd"),
                    to_timestamp(col("posted_at"), "MM/dd/yyyy")
                )
            )
            .withColumn(
                "offer_type_quality",
                when(
                    col("offer_type").isNull(),
                    lit("allowed_missing")
                )
                .when(
                    col("offer_type").isin("Job", "Internship"),
                    lit("valid")
                )
                .otherwise(lit("invalid"))
            )
        )

        print("Initializing Great Expectations...")

        context = gx.get_context(mode="ephemeral")

        datasource = context.data_sources.add_spark(
            name="silver_spark",
            persist=False
        )

        asset = datasource.add_dataframe_asset(
            name="silver_job_postings"
        )

        batch_definition = asset.add_batch_definition_whole_dataframe(
            name="silver_batch"
        )

        batch = batch_definition.get_batch(
            batch_parameters={"dataframe": quality_df}
        )

        suite = ExpectationSuite(
            name="silver_quality_suite"
        )

        # 1. Expected number of records
        suite.add_expectation(
            ExpectTableRowCountToEqual(
                value=EXPECTED_ROWS
            )
        )

        # 2. Job IDs must not be null
        suite.add_expectation(
            ExpectColumnValuesToNotBeNull(
                column="job_id"
            )
        )

        # 3. Job IDs must be unique
        suite.add_expectation(
            ExpectColumnValuesToBeUnique(
                column="job_id"
            )
        )

        # 4. Required columns must exist
        for column in [
            "job_id",
            "title",
            "country",
            "posted_at"
        ]:
            suite.add_expectation(
                ExpectColumnToExist(
                    column=column
                )
            )

        # 5. Country values must belong to normalized groups
        suite.add_expectation(
            ExpectColumnValuesToBeInSet(
                column="country",
                value_set=[
                    "International",
                    "Uncertain",
                    "Morocco"
                ]
            )
        )

        # 6. Offer type must be Job or Internship.
        # Missing values are explicitly tolerated.
        suite.add_expectation(
            ExpectColumnValuesToBeInSet(
                column="offer_type_quality",
                value_set=[
                    "valid",
                    "allowed_missing"
                ]
            )
        )

        # 7. At least 98% of posted_at values must be valid dates
        suite.add_expectation(
            ExpectColumnProportionOfNonNullValuesToBeBetween(
                column="posted_at_parsed",
                min_value=0.98,
                max_value=1.0
            )
        )

        print("\nRunning Great Expectations checks...")

        validation_result = batch.validate(
            suite,
            result_format="SUMMARY"
        )

        print("\n" + "=" * 65)
        print("VALIDATION RESULTS")
        print("=" * 65)

        for item in validation_result.results:
            expectation_type = item.expectation_config.type
            status = "PASS" if item.success else "FAIL"
            print(f"[{status}] {expectation_type}")

        print("-" * 65)
        print(
            f"Overall success: {validation_result.success}"
        )
        print(
            f"Statistics: {validation_result.statistics}"
        )

        if validation_result.success:
            print(
                "\nSUCCESS: Silver data quality validation passed."
            )
            return 0

        print(
            "\nWARNING: Some data quality checks failed."
        )
        return 1

    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
