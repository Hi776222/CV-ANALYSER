
from pathlib import Path

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable

from pyspark.sql import SparkSession, Window
from pyspark.sql.functions import (
    col,
    trim,
    regexp_replace,
    current_timestamp,
    row_number,
    to_timestamp,
    coalesce,
    regexp_extract,
    lower,
    when,
    lit,
)

# =====================================================
# 1. PATHS
# =====================================================

ROOT = Path(__file__).resolve().parents[2]

BRONZE = ROOT / "data" / "lake" / "bronze" / "job_postings_streaming"
SILVER = ROOT / "data" / "lake" / "silver" / "job_postings_streaming"

# =====================================================
# 2. SPARK SESSION
# =====================================================

def create_spark_session():
    builder = (
        SparkSession.builder
        .appName("SmartCV-Streaming-Bronze-To-Silver")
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
# 3. SCHEMA VALIDATION
# =====================================================

def validate_schema(source_df, target_df):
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
            "Streaming Silver schema mismatch. "
            "No existing data was modified. "
            f"Source-only: {set(source_schema) - set(target_schema)}; "
            f"Target-only: {set(target_schema) - set(source_schema)}"
        )


# =====================================================
# 4. CLEAN AND TRANSFORM
# =====================================================

def transform_bronze(df):

    # Clean text fields.
    df = (
        df
        .withColumn("job_id", trim(col("job_id")))
        .withColumn(
            "title",
            regexp_replace(trim(col("title")), r"\s+", " ")
        )
        .withColumn("url", trim(col("url")))
        .withColumn(
            "description",
            regexp_replace(
                regexp_replace(col("description"), r"<[^>]*>", " "),
                r"\s+",
                " "
            )
        )
        .withColumn("description", trim(col("description")))
    )

    # Filter invalid records.
    df = df.filter(
        col("job_id").isNotNull()
        & (col("job_id") != "")
        & col("title").isNotNull()
        & (col("title") != "")
        & col("url").isNotNull()
        & (col("url") != "")
    )

    # Deduplicate source by job_id.
    window = (
        Window
        .partitionBy("job_id")
        .orderBy(
            coalesce(
                col("ingestion_timestamp"),
                col("kafka_timestamp")
            ).desc_nulls_last(),
            col("offset").desc_nulls_last()
        )
    )

    df = (
        df
        .withColumn("_rn", row_number().over(window))
        .filter(col("_rn") == 1)
        .drop("_rn")
    )

    # Extract company.
    description_company = regexp_extract(
        col("description"),
        r"(?i)^([^,.;]{2,100}),\s*(?:soci[eé]t[eé]|acteur|fabricant|entreprise|groupe|leader|sp[eé]cialiste|cabinet|recherche)",
        1
    )

    title_company = regexp_extract(
        col("title"),
        r"\s+-\s+(.+)$",
        1
    )

    df = df.withColumn(
        "company",
        when(
            trim(description_company) != "",
            trim(description_company)
        ).otherwise(
            when(
                trim(title_company) != "",
                trim(title_company)
            ).otherwise(lit(None).cast("string"))
        )
    )

    df = df.withColumn(
        "company",
        when(
            lower(col("company")).startswith("société du secteur"),
            lit(None).cast("string")
        ).otherwise(col("company"))
    )

    # Extract Moroccan city.
    cities = [
        ("Casablanca", r"Casablanca(?:\s+(?:Maârif|Maarif))?"),
        ("Rabat", r"Rabat"),
        ("Marrakech", r"Marrakech"),
        ("Tanger", r"Tanger"),
        ("Kénitra", r"K[eé]nitra"),
        ("Salé", r"Sal[eé]"),
        ("Ouezzane", r"Ouezzane"),
        ("Agadir", r"Agadir"),
        ("Fès", r"F[eè]s"),
        ("Meknès", r"Mekn[eè]s"),
        ("Oujda", r"Oujda"),
        ("Tétouan", r"T[eé]touan"),
        ("Safi", r"Safi"),
        ("El Jadida", r"El Jadida"),
        ("Mohammedia", r"Mohammedia"),
        ("Béni Mellal", r"B[eé]ni Mellal"),
        ("Khouribga", r"Khouribga"),
        ("Settat", r"Settat"),
        ("Nador", r"Nador"),
        ("Essaouira", r"Essaouira"),
        ("Berkane", r"Berkane"),
        ("Larache", r"Larache"),
        ("Taza", r"Taza"),
        ("Ifrane", r"Ifrane"),
        ("Laâyoune", r"Laâyoune"),
        ("Dakhla", r"Dakhla"),
        ("Errachidia", r"Errachidia"),
        ("Ouarzazate", r"Ouarzazate"),
        ("Guelmim", r"Guelmim"),
        ("Taroudant", r"Taroudant"),
    ]

    location_expression = lit(None).cast("string")

    for city, pattern in reversed(cities):
        city_pattern = rf"(?i)(?<![\p{{L}}])({pattern})(?![\p{{L}}])"

        location_expression = when(
            col("title").rlike(city_pattern),
            lit(city)
        ).otherwise(location_expression)

    df = df.withColumn(
        "job_location",
        location_expression
    )

    # Extract contract type.
    title_lower = lower(col("title"))

    df = df.withColumn(
        "offer_type",
        when(title_lower.contains("freelance"), "Freelance")
        .when(title_lower.rlike(r"int[eé]rim"), "Intérim")
        .when(title_lower.contains("stage"), "Stage")
        .when(title_lower.contains("cdi"), "CDI")
        .when(title_lower.contains("cdd"), "CDD")
        .otherwise(lit(None).cast("string"))
    )

    # Convert publication date.
    df = (
        df
        .withColumn(
            "published_at",
            to_timestamp(
                col("posted_at"),
                "EEE, dd MMM yyyy HH:mm:ss z"
            )
        )
        .withColumn(
            "processing_timestamp",
            current_timestamp()
        )
    )

    return df


# =====================================================
# 5. SAFE INSERT-ONLY MERGE
# =====================================================

def merge_into_silver(spark, silver_df):

    SILVER.parent.mkdir(parents=True, exist_ok=True)

    source_count = silver_df.count()

    print("DEDUPLICATED SOURCE ROWS:", source_count)

    if DeltaTable.isDeltaTable(spark, str(SILVER)):

        print("Existing Streaming Silver Delta table found.")

        target_df = (
            spark.read.format("delta")
            .load(str(SILVER))
        )

        # Validate schema before writing.
        validate_schema(silver_df, target_df)

        # Verify source uniqueness.
        source_duplicates = (
            silver_df.groupBy("job_id")
            .count()
            .filter(col("count") > 1)
            .limit(1)
            .count()
        )

        if source_duplicates:
            raise RuntimeError(
                "Duplicate job_id in source. Silver not modified."
            )

        # Verify target uniqueness.
        target_duplicates = (
            target_df.groupBy("job_id")
            .count()
            .filter(col("count") > 1)
            .limit(1)
            .count()
        )

        if target_duplicates:
            raise RuntimeError(
                "Duplicate job_id in existing Silver. "
                "Silver not modified."
            )

        target = DeltaTable.forPath(spark, str(SILVER))

        (
            target.alias("target")
            .merge(
                silver_df.alias("source"),
                "target.job_id = source.job_id"
            )
            .whenNotMatchedInsertAll()
            .execute()
        )

        print(
            "SUCCESS: New jobs inserted. "
            "Existing Silver records preserved."
        )

    else:

        print("Streaming Silver does not exist. Creating initial table.")

        (
            silver_df.write
            .format("delta")
            .mode("errorifexists")
            .save(str(SILVER))
        )

        print("SUCCESS: Initial Streaming Silver created.")


# =====================================================
# 6. MAIN
# =====================================================

def main():

    if not BRONZE.exists():
        raise FileNotFoundError(
            f"Streaming Bronze path not found: {BRONZE}"
        )

    spark = create_spark_session()

    try:

        print("=" * 55)
        print("SMART CV ANALYZER - STREAMING BRONZE TO SILVER")
        print("=" * 55)

        if not DeltaTable.isDeltaTable(spark, str(BRONZE)):
            raise RuntimeError(
                "Streaming Bronze is not a valid Delta table."
            )

        bronze_df = (
            spark.read.format("delta")
            .load(str(BRONZE))
        )

        bronze_total = bronze_df.count()

        print("ORIGINAL BRONZE ROWS:", bronze_total)

        silver_df = transform_bronze(bronze_df)

        source_count = silver_df.count()

        print("VALID DEDUPLICATED ROWS:", source_count)

        if source_count == 0:
            print("No valid streaming records to process.")
            return

        merge_into_silver(spark, silver_df)

        # Validate final Silver.
        result = (
            spark.read.format("delta")
            .load(str(SILVER))
        )

        silver_total = result.count()
        distinct_ids = result.select("job_id").distinct().count()

        duplicate_ids = silver_total - distinct_ids

        null_titles = result.filter(
            col("title").isNull() | (col("title") == "")
        ).count()

        null_urls = result.filter(
            col("url").isNull() | (col("url") == "")
        ).count()

        companies_found = result.filter(
            col("company").isNotNull() & (col("company") != "")
        ).count()

        locations_found = result.filter(
            col("job_location").isNotNull()
            & (col("job_location") != "")
        ).count()

        offer_types_found = result.filter(
            col("offer_type").isNotNull()
            & (col("offer_type") != "")
        ).count()

        print("\n========== STREAMING SILVER CHECK ==========")
        print("ORIGINAL BRONZE ROWS:", bronze_total)
        print("SOURCE ROWS:", source_count)
        print("SILVER ROWS:", silver_total)
        print("DISTINCT JOB IDs:", distinct_ids)
        print("DUPLICATE IDs:", duplicate_ids)
        print("NULL OR EMPTY TITLES:", null_titles)
        print("NULL OR EMPTY URLS:", null_urls)

        print("\n========== EXTRACTED FIELDS ==========")
        print("COMPANIES FOUND:", companies_found)
        print("LOCATIONS FOUND:", locations_found)
        print("OFFER TYPES FOUND:", offer_types_found)

        print("\nSAMPLE SILVER JOBS:")

        result.select(
            "title",
            "company",
            "job_location",
            "offer_type",
            "posted_at",
            "published_at"
        ).show(20, truncate=False)

        if duplicate_ids != 0 or null_titles != 0 or null_urls != 0:
            raise RuntimeError(
                "Streaming Silver validation failed."
            )

        print("\nSTREAMING BRONZE TO SILVER: SUCCESS")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
