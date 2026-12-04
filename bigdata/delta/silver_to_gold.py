from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from delta import configure_spark_with_delta_pip


BASE_DIR = Path(__file__).resolve().parents[2]

SILVER_PATH = BASE_DIR / "data" / "lake" / "silver" / "job_postings"
GOLD_BASE_PATH = BASE_DIR / "data" / "lake" / "gold"

TABLES = [
    "job_market_overview",
    "job_market_by_country",
    "job_market_by_category",
    "job_market_by_seniority",
    "job_market_by_language",
    "job_market_by_month",
]


def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("Silver-To-Gold-Job-Market")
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


def normalize_dimension(df, column_name):
    return F.coalesce(
        F.when(
            F.trim(F.col(column_name)) == "",
            None
        ).otherwise(F.trim(F.col(column_name))),
        F.lit("Unknown")
    )


def build_gold_tables(silver_df):
    # Parse ISO timestamps. Invalid or missing dates remain null.
    df = (
        silver_df
        .withColumn(
            "parsed_date",
            F.to_timestamp("posted_at")
        )
        .withColumn("country_clean", normalize_dimension(silver_df, "country"))
        .withColumn("offer_type_clean", normalize_dimension(silver_df, "offer_type"))
        .withColumn("category_clean", normalize_dimension(silver_df, "category"))
        .withColumn("seniority_clean", normalize_dimension(silver_df, "seniority"))
        .withColumn("language_clean", normalize_dimension(silver_df, "language"))
        .withColumn("company_clean", normalize_dimension(silver_df, "company"))
        .withColumn("year", F.year("parsed_date"))
        .withColumn("month", F.month("parsed_date"))
        .withColumn("year_month", F.date_format("parsed_date", "yyyy-MM"))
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
            F.when(F.col("parsed_date").isNotNull(), 1).otherwise(0)
        ).alias("valid_posted_dates"),
        F.sum(
            F.when(F.col("parsed_date").isNull(), 1).otherwise(0)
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
        df.filter(F.col("parsed_date").isNotNull())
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


def main():
    if not SILVER_PATH.exists():
        raise FileNotFoundError(f"Silver table not found: {SILVER_PATH}")

    # Refuse to overwrite any existing Gold table.
    existing = [
        name for name in TABLES
        if (GOLD_BASE_PATH / name).exists()
    ]

    if existing:
        raise FileExistsError(
            "Refusing to overwrite existing Gold tables: "
            + ", ".join(existing)
        )

    spark = create_spark_session()

    try:
        print("\n=== SILVER TO GOLD: JOB MARKET ANALYTICS ===")

        silver_df = spark.read.format("delta").load(str(SILVER_PATH))
        silver_count = silver_df.count()

        print(f"Silver input rows: {silver_count}")

        gold_tables = build_gold_tables(silver_df)

        for table_name, table_df in gold_tables.items():
            output_path = GOLD_BASE_PATH / table_name

            (
                table_df.write
                .format("delta")
                .mode("errorifexists")
                .save(str(output_path))
            )

            print(f"Created: {table_name} | Rows: {table_df.count()}")

        print("\n=== GOLD VALIDATION ===")

        overview_result = (
            spark.read.format("delta")
            .load(str(GOLD_BASE_PATH / "job_market_overview"))
        )

        overview_result.show(truncate=False)

        country_result = (
            spark.read.format("delta")
            .load(str(GOLD_BASE_PATH / "job_market_by_country"))
        )

        country_total = country_result.agg(
            F.sum("offers_count").alias("total")
        ).first()["total"]

        category_result = (
            spark.read.format("delta")
            .load(str(GOLD_BASE_PATH / "job_market_by_category"))
        )

        category_total = category_result.agg(
            F.sum("offers_count").alias("total")
        ).first()["total"]

        print(f"Silver rows: {silver_count}")
        print(f"Country aggregation total: {country_total}")
        print(f"Category aggregation total: {category_total}")

        if country_total != silver_count or category_total != silver_count:
            raise RuntimeError("Gold aggregation validation failed.")

        print("\nSUCCESS: All 6 Gold Delta tables created and validated.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
