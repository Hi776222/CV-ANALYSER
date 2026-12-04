
from pathlib import Path
import pandas as pd
import json

# =====================================================
# 1. PATHS
# =====================================================

ROOT_DIR = Path(__file__).resolve().parents[1]

JOBS_FILE = ROOT_DIR / "data" / "processed" / "jobs_clean.csv"
CV_FILE = ROOT_DIR / "data" / "processed" / "cv_text_clean.csv"

REPORT_DIR = ROOT_DIR / "data" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# =====================================================
# 2. LOAD DATA
# =====================================================

def load_data(file_path):
    if not file_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {file_path}")

    return pd.read_csv(file_path)


# =====================================================
# 3. PROFILE JOB DATA
# =====================================================

def profile_jobs():

    print("\n========== JOB DATA PROFILING ==========")

    df = load_data(JOBS_FILE)

    report = {}

    report["total_offers"] = int(len(df))
    report["total_columns"] = int(len(df.columns))

    # Missing values
    missing = df.isna().sum()
    missing_percentage = (missing / len(df) * 100).round(2)

    missing_report = pd.DataFrame({
        "missing_values": missing,
        "missing_percentage": missing_percentage
    })

    print("\n--- Missing Values ---")
    print(missing_report.to_string())

    report["missing_values"] = {
        col: {
            "count": int(missing[col]),
            "percentage": float(missing_percentage[col])
        }
        for col in df.columns
    }

    # Duplicates
    report["duplicate_job_ids"] = int(df["job_id"].duplicated().sum())

    report["duplicate_urls"] = int(
        df["url"].dropna().duplicated().sum()
    )

    # Distributions
    distributions = [
        "source_dataset",
        "country",
        "offer_type",
        "language",
        "category",
        "seniority"
    ]

    report["distributions"] = {}

    for column in distributions:

        if column not in df.columns:
            continue

        counts = df[column].fillna("Unknown").value_counts()

        report["distributions"][column] = {
            str(key): int(value)
            for key, value in counts.items()
        }

        print(f"\n--- Distribution: {column} ---")
        print(counts.head(20).to_string())

    # Text quality
    text_columns = ["title", "description", "company"]

    report["text_quality"] = {}

    for column in text_columns:

        if column not in df.columns:
            continue

        lengths = df[column].fillna("").astype(str).str.len()

        report["text_quality"][column] = {
            "empty_values": int((lengths == 0).sum()),
            "average_length": round(float(lengths.mean()), 2),
            "minimum_length": int(lengths.min()),
            "maximum_length": int(lengths.max())
        }

    # Save missing values as CSV
    missing_report.to_csv(
        REPORT_DIR / "jobs_missing_values.csv",
        encoding="utf-8-sig"
    )

    return report


# =====================================================
# 4. PROFILE CV DATA
# =====================================================

def profile_cvs():

    print("\n========== CV DATA PROFILING ==========")

    df = load_data(CV_FILE)

    report = {}

    report["total_cvs"] = int(len(df))

    # Extraction status
    status_counts = df["extraction_status"].fillna(
        "Unknown"
    ).value_counts()

    report["extraction_status"] = {
        str(key): int(value)
        for key, value in status_counts.items()
    }

    # Text length
    lengths = df["extracted_text"].fillna("").astype(str).str.len()

    report["text_quality"] = {
        "empty_texts": int((lengths == 0).sum()),
        "average_length": round(float(lengths.mean()), 2),
        "minimum_length": int(lengths.min()),
        "maximum_length": int(lengths.max())
    }

    # Formats
    formats = df["file_format"].fillna("Unknown").value_counts()

    report["file_formats"] = {
        str(key): int(value)
        for key, value in formats.items()
    }

    print("\n--- Extraction Status ---")
    print(status_counts.to_string())

    print("\n--- CV Formats ---")
    print(formats.to_string())

    print("\n--- Text Length ---")
    print(lengths.describe().to_string())

    return report


# =====================================================
# 5. MAIN
# =====================================================

if __name__ == "__main__":

    jobs_report = profile_jobs()
    cvs_report = profile_cvs()

    final_report = {
        "jobs": jobs_report,
        "cvs": cvs_report
    }

    output_file = REPORT_DIR / "data_quality_report.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            final_report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n========== PROFILING TERMINÉ ==========")
    print(f"Rapport créé : {output_file}")
