
from pathlib import Path
import pandas as pd


# =====================================================
# 1. PATHS
# =====================================================

ROOT_DIR = Path(__file__).resolve().parents[1]

JOBS_FILE = ROOT_DIR / "data" / "processed" / "jobs_clean.csv"
CV_FILE = ROOT_DIR / "data" / "processed" / "cv_text_clean.csv"


# =====================================================
# 2. LOAD DATA
# =====================================================

def load_data(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {file_path}"
        )

    return pd.read_csv(file_path)


# =====================================================
# 3. VALIDATE JOBS
# =====================================================

def validate_jobs():

    print("\n========== JOBS VALIDATION ==========")

    jobs = load_data(JOBS_FILE)

    print(f"Total jobs: {len(jobs)}")

    # Required columns
    required_columns = [
        "job_id",
        "title",
        "country",
        "offer_type",
        "source_dataset"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in jobs.columns
    ]

    if missing_columns:
        print("Missing columns:", missing_columns)
        return

    # Missing values
    print(
        "Missing titles:",
        jobs["title"].isna().sum()
    )

    print(
        "Missing companies:",
        jobs["company"].isna().sum()
    )

    print(
        "Missing descriptions:",
        jobs["description"].isna().sum()
    )

    # Duplicate checks
    print(
        "Duplicate job IDs:",
        jobs["job_id"].duplicated().sum()
    )

    print(
        "Duplicate URLs:",
        jobs["url"].dropna().duplicated().sum()
    )

    # Country distribution
    print("\nCountry distribution:")
    print(jobs["country"].value_counts().to_string())

    # Offer type distribution
    print("\nOffer type distribution:")
    print(jobs["offer_type"].value_counts().to_string())

    # Source distribution
    print("\nSource distribution:")
    print(jobs["source_dataset"].value_counts().to_string())

    # Company domain
    if "company_domain" in jobs.columns:

        print(
            "\nAvailable company domains:",
            jobs["company_domain"].notna().sum()
        )

    # Basic consistency checks
    print("\n--- Consistency checks ---")

    print(
        "Empty titles:",
        (jobs["title"].fillna("").str.strip() == "").sum()
    )

    print(
        "Empty job IDs:",
        (jobs["job_id"].fillna("").str.strip() == "").sum()
    )

    print(
        "Invalid offer types:",
        (~jobs["offer_type"].isin(
            ["Job", "Internship"]
        )).sum()
    )


# =====================================================
# 4. VALIDATE CVS
# =====================================================

def validate_cvs():

    print("\n========== CV VALIDATION ==========")

    cvs = load_data(CV_FILE)

    print(f"Total CVs: {len(cvs)}")

    print(
        "Empty extracted texts:",
        cvs["extracted_text"].isna().sum()
    )

    print(
        "Empty text lengths:",
        (cvs["text_length"] == 0).sum()
    )

    print(
        "Minimum text length:",
        cvs["text_length"].min()
    )

    print(
        "Maximum text length:",
        cvs["text_length"].max()
    )

    print("\nExtraction status:")
    print(cvs["extraction_status"].value_counts().to_string())

    print("\nCV formats:")
    print(cvs["file_format"].value_counts().to_string())

    print(
        "\nDuplicate CV IDs:",
        cvs["cv_id"].duplicated().sum()
    )


# =====================================================
# 5. MAIN
# =====================================================

if __name__ == "__main__":

    validate_jobs()

    validate_cvs()

    print("\n========== VALIDATION TERMINÉE ==========")
