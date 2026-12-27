\
"""Export existing Smart CV Batch Gold Delta tables to a dedicated PostgreSQL DB.

Run this script from the Smart_CV_Analyzer project root with its existing .venv.
It reads Delta only; it does not modify or delete any Gold data.
The PostgreSQL target tables are replaced on each successful export.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_ROOT = PROJECT_ROOT / "data" / "lake" / "gold" / "jobs_batch"

TABLES = (
    "job_market_overview",
    "job_market_by_country",
    "job_market_by_category",
    "job_market_by_seniority",
    "job_market_by_language",
    "job_market_by_month",
)

JDBC_URL = os.getenv(
    "SMART_CV_ANALYTICS_JDBC_URL",
    "jdbc:postgresql://localhost:5433/smart_cv_analytics",
)
DB_USER = os.getenv("SMART_CV_ANALYTICS_DB_USER", "smartcv")
DB_PASSWORD = os.getenv(
    "SMART_CV_ANALYTICS_DB_PASSWORD",
    "smartcv_analytics_dev_2026",
)
POSTGRES_DRIVER = "org.postgresql.Driver"
POSTGRES_PACKAGE = "org.postgresql:postgresql:42.7.5"


def build_spark() -> SparkSession:
    builder = (
        SparkSession.builder
        .appName("SmartCV-Gold-To-Analytics-PostgreSQL")
        .master("local[2]")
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

    return configure_spark_with_delta_pip(
        builder,
        extra_packages=[POSTGRES_PACKAGE],
    ).getOrCreate()


def main() -> int:
    missing = [
        name for name in TABLES
        if not (GOLD_ROOT / name).is_dir()
    ]
    if missing:
        print(f"ERROR: Missing Gold Delta folders under {GOLD_ROOT}: {missing}")
        return 1

    spark = build_spark()
    try:
        print(f"Gold source: {GOLD_ROOT}")
        print(f"PostgreSQL target: {JDBC_URL}")

        for table_name in TABLES:
            delta_path = GOLD_ROOT / table_name
            df = spark.read.format("delta").load(str(delta_path))
            row_count = df.count()

            print(
                f"Exporting {table_name}: "
                f"{row_count} rows; columns={df.columns}"
            )

            (
                df.coalesce(1)
                .write
                .format("jdbc")
                .option("url", JDBC_URL)
                .option("dbtable", table_name)
                .option("user", DB_USER)
                .option("password", DB_PASSWORD)
                .option("driver", POSTGRES_DRIVER)
                .option("batchsize", "1000")
                .mode("overwrite")
                .save()
            )

            print(f"SUCCESS: {table_name} exported")

        print("SUCCESS: All six Batch Gold tables exported.")
        return 0

    except Exception as exc:  # noqa: BLE001 - print useful Spark/JDBC error
        print(f"ERROR exporting Gold tables: {exc}", file=sys.stderr)
        raise
    finally:
        spark.stop()


if __name__ == "__main__":
    raise SystemExit(main())
