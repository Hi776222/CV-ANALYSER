
from pathlib import Path

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


BASE_DIR = Path(__file__).resolve().parents[2]

SILVER_PATH = BASE_DIR / "data" / "lake" / "silver" / "job_postings_batch"
GOLD_BASE_PATH = BASE_DIR / "data" / "lake" / "gold" / "jobs_batch"

TABLE_KEYS = {
    "job_market_overview": [],
    "job_market_by_country": ["country", "offer_type"],
    "job_market_by_category": ["category"],
    "job_market_by_seniority": ["seniority"],
    "job_market_by_language": ["language"],
    "job_market_by_month": ["year", "month"],
}


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("Batch-Silver-To-Batch-Gold-Incremental")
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


def normalize_dimension(column_name):
    return F.coalesce(
        F.when(
            F.trim(F.col(column_name)) == "",
            None
        ).otherwise(F.trim(F.col(column_name))),
        F.lit("Unknown")
    )


def build_gold_tables(silver_df):
    df = (
        silver_df
        .withColumn("country_clean", normalize_dimension("country"))
        .withColumn("offer_type_clean", normalize_dimension("offer_type"))
        .withColumn("category_clean", normalize_dimension("category"))
        .withColumn("seniority_clean", normalize_dimension("seniority"))
        .withColumn("language_clean", normalize_dimension("language"))
        .withColumn("year", F.year("posted_at"))
        .withColumn("month", F.month("posted_at"))
        .withColumn("year_month", F.date_format("posted_at", "yyyy-MM"))
    )

    overview = df.agg(
        F.count("*").alias("total_offers"),
        F.sum(
            F.when(F.col("offer_type_clean") == "Job", 1).otherwise(0)
        ).alias("job_offers"),
        F.sum(
            F.when(F.col("offer_type_clean") == "Internship", 1).otherwise(0)
        ).alias("internship_offers"),
        F.countDistinct("country_clean").alias("countries_count"),
        F.countDistinct("category_clean").alias("categories_count"),
        F.sum(
            F.when(F.col("posted_at").isNotNull(), 1).otherwise(0)
        ).alias("valid_posted_dates"),
        F.sum(
            F.when(F.col("posted_at").isNull(), 1).otherwise(0)
        ).alias("missing_or_invalid_dates"),
    )

    by_country = (
        df.groupBy("country_clean", "offer_type_clean")
        .agg(F.count("*").alias("offers_count"))
        .withColumnRenamed("country_clean", "country")
        .withColumnRenamed("offer_type_clean", "offer_type")
    )

    by_category = (
        df.groupBy("category_clean")
        .agg(F.count("*").alias("offers_count"))
        .withColumnRenamed("category_clean", "category")
    )

    by_seniority = (
        df.groupBy("seniority_clean")
        .agg(F.count("*").alias("offers_count"))
        .withColumnRenamed("seniority_clean", "seniority")
    )

    by_language = (
        df.groupBy("language_clean")
        .agg(F.count("*").alias("offers_count"))
        .withColumnRenamed("language_clean", "language")
    )

    by_month = (
        df.filter(F.col("posted_at").isNotNull())
        .groupBy("year", "month", "year_month")
        .agg(
            F.count("*").alias("offers_count"),
            F.sum(
                F.when(F.col("offer_type_clean") == "Job", 1).otherwise(0)
            ).alias("job_offers"),
            F.sum(
                F.when(F.col("offer_type_clean") == "Internship", 1).otherwise(0)
            ).alias("internship_offers"),
        )
        .orderBy("year", "month")
    )

    return {
        "job_market_overview": overview,
        "job_market_by_country": by_country,
        "job_market_by_category": by_category,
        "job_market_by_seniority": by_seniority,
        "job_market_by_language": by_language,
        "job_market_by_month": by_month,
    }


def validate_schema(source_df, target_df, table_name):
    source_schema = {
        field.name: field.dataType.json()
        for field in source_df.schema.fields
    }
    target_schema = {
        field.name: field.dataType.json()
        for field in target_df.schema.fields
    }

    if source_schema != target_schema:
        raise RuntimeError(
            f"Schema mismatch in {table_name}. "
            f"Source={source_schema}; Target={target_schema}. "
            "No Gold table has been modified."
        )


def validate_unique_keys(df, keys, table_name, side):
    if not keys:
        return

    duplicate_exists = (
        df.groupBy(*keys)
        .count()
        .filter(F.col("count") > 1)
        .limit(1)
        .count()
    )

    if duplicate_exists:
        raise RuntimeError(
            f"Duplicate keys found in {table_name} ({side}). "
            "No Gold table has been modified."
        )

    null_condition = None
    for key in keys:
        condition = F.col(key).isNull()
        null_condition = (
            condition if null_condition is None
            else null_condition | condition
        )

    if df.filter(null_condition).limit(1).count():
        raise RuntimeError(
            f"Null merge key found in {table_name} ({side}). "
            "No Gold table has been modified."
        )


def validate_existing_gold(spark, gold_tables):
    targets = {}

    # Validate ALL six tables before modifying ANY of them.
    for table_name, source_df in gold_tables.items():
        target_path = GOLD_BASE_PATH / table_name

        if not target_path.exists():
            raise FileNotFoundError(
                f"Existing Gold table missing: {target_path}. "
                "This script only updates existing Delta tables."
            )

        if not DeltaTable.isDeltaTable(spark, str(target_path)):
            raise RuntimeError(
                f"Not a valid Delta table: {target_path}"
            )

        target_df = (
            spark.read.format("delta")
            .load(str(target_path))
        )

        validate_schema(source_df, target_df, table_name)

        keys = TABLE_KEYS[table_name]

        if keys:
            validate_unique_keys(
                source_df, keys, table_name, "source"
            )
            validate_unique_keys(
                target_df, keys, table_name, "target"
            )
        else:
            if source_df.count() != 1 or target_df.count() != 1:
                raise RuntimeError(
                    f"{table_name} must contain exactly one row "
                    "in both source and target. No Gold table "
                    "has been modified."
                )

        targets[table_name] = target_df

    return targets


def validate_aggregations(gold_tables, silver_count):
    for table_name in [
        "job_market_by_country",
        "job_market_by_category",
        "job_market_by_seniority",
        "job_market_by_language",
    ]:
        total = (
            gold_tables[table_name]
            .agg(F.sum("offers_count").alias("total"))
            .first()["total"]
        )

        if total != silver_count:
            raise RuntimeError(
                f"Validation failed for {table_name}: "
                f"Silver={silver_count}, Gold={total}"
            )

    overview = gold_tables["job_market_overview"].first()

    if overview["total_offers"] != silver_count:
        raise RuntimeError("Overview total does not match Silver.")

    dated_total = (
        gold_tables["job_market_by_month"]
        .agg(F.sum("offers_count").alias("total"))
        .first()["total"]
    ) or 0

    if dated_total != overview["valid_posted_dates"]:
        raise RuntimeError(
            "Monthly aggregation does not match valid posted dates."
        )


def merge_gold_table(spark, table_name, source_df):
    target_path = str(GOLD_BASE_PATH / table_name)
    target = DeltaTable.forPath(spark, target_path)

    keys = TABLE_KEYS[table_name]

    if keys:
        condition = " AND ".join(
            [f"t.`{key}` = s.`{key}`" for key in keys]
        )
    else:
        # Overview contains exactly one source row and one target row.
        condition = "true"

    (
        target.alias("t")
        .merge(source_df.alias("s"), condition)
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .whenNotMatchedBySourceDelete()
        .execute()
    )

    print(f"SUCCESS: Incrementally reconciled {table_name}")


def main():
    if not SILVER_PATH.exists():
        raise FileNotFoundError(
            f"Batch Silver not found: {SILVER_PATH}"
        )

    if not GOLD_BASE_PATH.exists():
        raise FileNotFoundError(
            f"Existing Batch Gold directory not found: {GOLD_BASE_PATH}"
        )

    spark = create_spark_session()

    try:
        print("\n=== BATCH SILVER TO BATCH GOLD ===")

        silver_df = (
            spark.read.format("delta")
            .load(str(SILVER_PATH))
        )

        silver_count = silver_df.count()

        if silver_count == 0:
            raise RuntimeError(
                "Batch Silver is empty. Gold will not be modified."
            )

        print(f"Batch Silver input rows: {silver_count}")

        gold_tables = build_gold_tables(silver_df)

        validate_aggregations(gold_tables, silver_count)

        print("\n=== VALIDATING EXISTING GOLD TABLES ===")

        validate_existing_gold(spark, gold_tables)

        print("\n=== MERGING GOLD TABLES ===")

        for table_name, table_df in gold_tables.items():
            merge_gold_table(spark, table_name, table_df)

        print("\n=== FINAL GOLD VALIDATION ===")

        final_overview = (
            spark.read.format("delta")
            .load(str(GOLD_BASE_PATH / "job_market_overview"))
        )

        final_overview.show(truncate=False)

        final_total = final_overview.first()["total_offers"]

        if final_total != silver_count:
            raise RuntimeError(
                f"Final overview mismatch: "
                f"Silver={silver_count}, Gold={final_total}"
            )

        print(
            "\nSUCCESS: All 6 existing Batch Gold Delta tables "
            "were reconciled without overwrite."
        )

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
