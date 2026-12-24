
from pathlib import Path

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    count,
    countDistinct,
    sum as spark_sum,
    when,
    min as spark_min,
    max as spark_max,
    to_date,
    current_timestamp,
)

# =====================================================
# 1. PATHS
# =====================================================

ROOT = Path(__file__).resolve().parents[2]

SILVER = ROOT / "data" / "lake" / "silver" / "job_postings_streaming"
GOLD = ROOT / "data" / "lake" / "gold" / "job_postings_streaming"

OVERVIEW_PATH = GOLD / "overview"
BY_DATE_PATH = GOLD / "by_date"
BY_TITLE_PATH = GOLD / "by_title"


# =====================================================
# 2. SPARK SESSION
# =====================================================

def create_spark_session():

    builder = (
        SparkSession.builder
        .appName("SmartCV-Streaming-Silver-To-Gold")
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
        .config("spark.sql.legacy.timeParserPolicy", "LEGACY")
    )

    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")

    return spark


# =====================================================
# 3. VALIDATION HELPERS
# =====================================================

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
            "No write performed for this table. "
            f"Source-only: {set(source_schema) - set(target_schema)}; "
            f"Target-only: {set(target_schema) - set(source_schema)}"
        )


def validate_unique_keys(df, key, table_name):

    duplicates = (
        df.groupBy(key)
        .count()
        .filter(
            col(key).isNull() | (col("count") > 1)
        )
        .limit(1)
        .count()
    )

    if duplicates:

        raise RuntimeError(
            f"Null or duplicate key in {table_name}: {key}"
        )


# =====================================================
# 4. SAFE DELTA RECONCILIATION
# =====================================================

def merge_snapshot(spark, source_df, target_path, table_name, key):

    if not DeltaTable.isDeltaTable(spark, str(target_path)):

        if target_path.exists():
            raise RuntimeError(
                f"{table_name} path exists but is not a valid Delta table. "
                "No overwrite will be attempted."
            )

        print(f"{table_name}: Creating initial Delta table.")

        (
            source_df.write
            .format("delta")
            .mode("errorifexists")
            .save(str(target_path))
        )

        return

    target_df = (
        spark.read.format("delta")
        .load(str(target_path))
    )

    validate_schema(source_df, target_df, table_name)
    validate_unique_keys(source_df, key, table_name)

    target = DeltaTable.forPath(spark, str(target_path))

    condition = f"target.`{key}` = source.`{key}`"

    (
        target.alias("target")
        .merge(
            source_df.alias("source"),
            condition
        )
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .whenNotMatchedBySourceDelete()
        .execute()
    )

    print(f"{table_name}: MERGE SUCCESS")


# =====================================================
# 5. MAIN
# =====================================================

def main():

    if not SILVER.exists():
        raise FileNotFoundError(
            f"Streaming Silver path not found: {SILVER}"
        )

    spark = create_spark_session()

    try:

        print("=" * 55)
        print("SMART CV ANALYZER - STREAMING SILVER TO GOLD")
        print("=" * 55)

        if not DeltaTable.isDeltaTable(spark, str(SILVER)):
            raise RuntimeError(
                "Streaming Silver is not a valid Delta table."
            )

        silver_df = (
            spark.read.format("delta")
            .load(str(SILVER))
        )

        total_silver = silver_df.count()

        print("SILVER ROWS:", total_silver)

        # -------------------------------------------------
        # GOLD OVERVIEW
        # -------------------------------------------------

        overview_df = silver_df.agg(

            count("*").alias("total_offers"),

            countDistinct("job_id").alias("distinct_jobs"),

            spark_sum(
                when(
                    col("description").isNotNull()
                    & (col("description") != ""),
                    1
                ).otherwise(0)
            ).alias("offers_with_description"),

            spark_min("published_at").alias("earliest_published_at"),

            spark_max("published_at").alias("latest_published_at")

        ).withColumn(
            "processing_timestamp",
            current_timestamp()
        )

        # -------------------------------------------------
        # GOLD BY DATE
        # -------------------------------------------------

        by_date_df = (
            silver_df
            .filter(col("published_at").isNotNull())
            .withColumn(
                "offer_date",
                to_date(col("published_at"))
            )
            .groupBy("offer_date")
            .agg(
                countDistinct("job_id").alias("total_offers")
            )
        )

        # -------------------------------------------------
        # GOLD BY TITLE
        # -------------------------------------------------

        by_title_df = (
            silver_df
            .filter(
                col("title").isNotNull()
                & (col("title") != "")
            )
            .groupBy("title")
            .agg(
                countDistinct("job_id").alias("total_offers")
            )
        )

        # -------------------------------------------------
        # PRE-WRITE VALIDATION
        # -------------------------------------------------

        print("\n========== PRE-WRITE VALIDATION ==========")

        validate_unique_keys(
            by_date_df,
            "offer_date",
            "by_date"
        )

        validate_unique_keys(
            by_title_df,
            "title",
            "by_title"
        )

        # Validate every existing table before starting merges.
        tables = [
            ("overview", overview_df, OVERVIEW_PATH, "total_offers"),
            ("by_date", by_date_df, BY_DATE_PATH, "offer_date"),
            ("by_title", by_title_df, BY_TITLE_PATH, "title"),
        ]

        for name, source_df, target_path, key in tables:

            if target_path.exists() and not DeltaTable.isDeltaTable(
                spark, str(target_path)
            ):
                raise RuntimeError(
                    f"{name} path exists but is not Delta. "
                    "No overwrite allowed."
                )

            if DeltaTable.isDeltaTable(spark, str(target_path)):

                target_df = (
                    spark.read.format("delta")
                    .load(str(target_path))
                )

                validate_schema(source_df, target_df, name)

                if name != "overview":
                    validate_unique_keys(target_df, key, name)

                elif target_df.count() != 1:
                    raise RuntimeError(
                        "Existing overview must contain exactly one row."
                    )

        if overview_df.count() != 1:
            raise RuntimeError(
                "Overview source must contain exactly one row."
            )

        # -------------------------------------------------
        # MERGE GOLD TABLES
        # -------------------------------------------------

        print("\n========== MERGING GOLD TABLES ==========")

        # Overview has exactly one row. Its key is a constant.
        overview_source = overview_df.withColumn(
            "_merge_key",
            col("total_offers") * 0
        )

        if DeltaTable.isDeltaTable(spark, str(OVERVIEW_PATH)):

            overview_target = DeltaTable.forPath(
                spark, str(OVERVIEW_PATH)
            )

            (
                overview_target.alias("target")
                .merge(
                    overview_source.alias("source"),
                    "target.total_offers * 0 = source._merge_key"
                )
                .whenMatchedUpdate(
                    set={
                        "total_offers": "source.total_offers",
                        "distinct_jobs": "source.distinct_jobs",
                        "offers_with_description": "source.offers_with_description",
                        "earliest_published_at": "source.earliest_published_at",
                        "latest_published_at": "source.latest_published_at",
                        "processing_timestamp": "source.processing_timestamp",
                    }
                )
                .whenNotMatchedInsert(
                    values={
                        "total_offers": "source.total_offers",
                        "distinct_jobs": "source.distinct_jobs",
                        "offers_with_description": "source.offers_with_description",
                        "earliest_published_at": "source.earliest_published_at",
                        "latest_published_at": "source.latest_published_at",
                        "processing_timestamp": "source.processing_timestamp",
                    }
                )
                .execute()
            )

        else:

            (
                overview_df.write
                .format("delta")
                .mode("errorifexists")
                .save(str(OVERVIEW_PATH))
            )

        print("OVERVIEW: MERGE SUCCESS")

        merge_snapshot(
            spark,
            by_date_df,
            BY_DATE_PATH,
            "by_date",
            "offer_date"
        )

        merge_snapshot(
            spark,
            by_title_df,
            BY_TITLE_PATH,
            "by_title",
            "title"
        )

        # -------------------------------------------------
        # FINAL VALIDATION
        # -------------------------------------------------

        gold_overview = (
            spark.read.format("delta")
            .load(str(OVERVIEW_PATH))
        )

        gold_by_date = (
            spark.read.format("delta")
            .load(str(BY_DATE_PATH))
        )

        gold_by_title = (
            spark.read.format("delta")
            .load(str(BY_TITLE_PATH))
        )

        if gold_overview.count() != 1:
            raise RuntimeError(
                "Gold overview validation failed."
            )

        overview = gold_overview.first()

        print("\n========== GOLD VALIDATION ==========")

        print("OVERVIEW ROWS:", gold_overview.count())
        print("TOTAL OFFERS:", overview["total_offers"])
        print("DISTINCT JOBS:", overview["distinct_jobs"])
        print(
            "OFFERS WITH DESCRIPTION:",
            overview["offers_with_description"]
        )

        print("BY DATE ROWS:", gold_by_date.count())
        print("BY TITLE ROWS:", gold_by_title.count())

        print("\n========== GOLD OVERVIEW ==========")
        gold_overview.show(truncate=False)

        print("\n========== OFFERS BY DATE ==========")
        gold_by_date.orderBy("offer_date").show(20, truncate=False)

        print("\n========== TOP JOB TITLES ==========")
        gold_by_title.orderBy(
            col("total_offers").desc(),
            col("title")
        ).show(20, truncate=False)

        print("\nGOLD PATH:", GOLD)
        print("\nSTREAMING SILVER TO GOLD: SUCCESS")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
