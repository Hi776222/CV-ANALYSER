
from pathlib import Path
import re
import json
import hashlib

import pandas as pd
import pymupdf as fitz
from docx import Document
from PIL import Image
import pytesseract


# =========================================================
# 1. PROJECT PATHS
# =========================================================

ROOT_DIR = Path(__file__).resolve().parents[1]

RAW_JOBS_DIR = ROOT_DIR / "data" / "raw" / "job_postings"
RAW_CV_DIR = ROOT_DIR / "data" / "raw" / "resumes"

PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "data" / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

JOBS_OUTPUT = PROCESSED_DIR / "jobs_clean.csv"
CV_OUTPUT = PROCESSED_DIR / "cv_text_clean.csv"


# =========================================================
# 2. GENERAL CLEANING FUNCTIONS
# =========================================================

def clean_text(value):
    """Nettoyer les espaces et les valeurs textuelles."""

    if pd.isna(value):
        return ""

    value = str(value)
    value = value.replace("\x00", " ")
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def normalize_column_name(column):
    """Normaliser les noms des colonnes."""

    column = str(column).strip().lower()
    column = re.sub(r"[^a-z0-9]+", "_", column)

    return column.strip("_")


def first_existing_value(row, possible_columns):
    """Retourner la première valeur non vide."""

    for column in possible_columns:

        if column in row.index:

            value = clean_text(row[column])

            if value:
                return value

    return ""


def generate_job_id(source, title, company, location, url):
    """Créer un identifiant stable pour chaque offre."""

    raw_value = "|".join([
        clean_text(source),
        clean_text(title),
        clean_text(company),
        clean_text(location),
        clean_text(url)
    ])

    return hashlib.sha256(
        raw_value.encode("utf-8")
    ).hexdigest()[:16]


# =========================================================
# 3. COUNTRY CLASSIFICATION
# =========================================================

MOROCCO_KEYWORDS = [
    "morocco",
    "maroc",
    "casablanca",
    "rabat",
    "marrakech",
    "tangier",
    "tanger",
    "agadir",
    "fes",
    "fez",
    "meknes",
    "kenitra",
    "oujda",
    "tetouan",
    "el jadida",
    "mohammedia",
    "beni mellal",
    "safi",
    "nador",
    "khouribga",
    "laayoune",
    "dakhla"
]


def classify_country(location, location_data=""):
    """
    Déterminer le pays à partir de Location Data.
    Utiliser Location comme source secondaire.
    """

    # 1. Source principale : Location Data
    if location_data:

        try:
            data = json.loads(str(location_data))

            if isinstance(data, dict):
                data = [data]

            if isinstance(data, list):

                for item in data:

                    if not isinstance(item, dict):
                        continue

                    country = clean_text(
                        item.get("country", "")
                    )

                    if country:

                        if country.lower() in ["morocco", "maroc"]:
                            return "Morocco"

                        return "International"

        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    # 2. Source secondaire : Location
    location = clean_text(location).lower()

    if not location:
        return "Uncertain"

    for keyword in MOROCCO_KEYWORDS:

        pattern = (
            r"(?<![a-z])"
            + re.escape(keyword)
            + r"(?![a-z])"
        )

        if re.search(pattern, location):
            return "Morocco"

    # 3. Reconnaître quelques pays dans Location
    international_keywords = [
        "united states",
        "usa",
        "united kingdom",
        "uk",
        "germany",
        "france",
        "india",
        "china",
        "japan",
        "romania",
        "brazil",
        "portugal",
        "singapore",
        "malaysia",
        "turkey",
        "mexico",
        "spain",
        "italy",
        "canada",
        "netherlands",
        "belgium",
        "switzerland",
        "poland",
        "australia",
        "indonesia",
        "south africa",
        "ireland",
        "sweden",
        "norway",
        "denmark",
        "finland",
        "austria",
        "czech republic",
        "hungary",
        "greece",
        "thailand",
        "south korea",
        "new zealand"
    ]

    for keyword in international_keywords:

        pattern = (
            r"(?<![a-z])"
            + re.escape(keyword)
            + r"(?![a-z])"
        )

        if re.search(pattern, location):
            return "International"

    return "Uncertain"


# =========================================================
# 4. JOB / INTERNSHIP CLASSIFICATION
# =========================================================

def classify_offer_type(title):
    """
    Classifier les offres à partir du titre uniquement.
    Cela évite les faux positifs provenant de la description.
    """

    title = clean_text(title).lower()

    internship_keywords = [
        "internship",
        "intern",
        "stagiaire",
        "stage",
        "pfe",
        "trainee",
        "apprenticeship",
        "apprenti",
        "alternance"
    ]

    for keyword in internship_keywords:

        pattern = (
            r"(?<![a-z])"
            + re.escape(keyword)
            + r"(?![a-z])"
        )

        if re.search(pattern, title):
            return "Internship"

    return "Job"


# =========================================================
# 5. READ JOB DATASETS
# =========================================================

def read_job_dataset(file_path):
    """Lire un CSV avec plusieurs encodages possibles."""

    encodings = [
        "utf-8",
        "utf-8-sig",
        "latin-1",
        "cp1252"
    ]

    for encoding in encodings:

        try:

            df = pd.read_csv(
                file_path,
                encoding=encoding,
                low_memory=False
            )

            print(f"\nFichier lu : {file_path.name}")
            print(f"Encodage : {encoding}")

            return df

        except UnicodeDecodeError:
            continue

    raise ValueError(
        f"Impossible de lire le fichier : {file_path.name}"
    )


# =========================================================
# 6. JOB DATA CLEANING
# =========================================================

def clean_jobs():

    print("\n========== JOBS CLEANING ==========")

    all_jobs = []

    dataset_files = [
        RAW_JOBS_DIR / "Job Posting.csv",
        RAW_JOBS_DIR / "morocco_jobs_sample.csv"
    ]

    for file_path in dataset_files:

        if not file_path.exists():

            print(f"Fichier introuvable : {file_path}")
            continue

        df = read_job_dataset(file_path)

        # Normaliser les noms des colonnes
        df.columns = [
            normalize_column_name(column)
            for column in df.columns
        ]

        print(f"Nombre de lignes : {len(df)}")

        for _, row in df.iterrows():

            # ---------------------------------------------
            # Informations principales
            # ---------------------------------------------

            title = first_existing_value(
                row,
                [
                    "title",
                    "job_opening_title",
                    "job_title"
                ]
            )

            company = first_existing_value(
                row,
                [
                    "company",
                    "company_name",
                    "employer"
                ]
            )

            # Domaine de l'entreprise
            company_domain = first_existing_value(
                row,
                [
                    "website_domain",
                    "company_domain",
                    "domain"
                ]
            )

            location = first_existing_value(
                row,
                [
                    "location",
                    "city",
                    "job_location"
                ]
            )

            # Informations géographiques structurées
            location_data = first_existing_value(
                row,
                [
                    "location_data"
                ]
            )

            description = first_existing_value(
                row,
                [
                    "description",
                    "job_description"
                ]
            )

            url = first_existing_value(
                row,
                [
                    "url",
                    "job_opening_url",
                    "job_url"
                ]
            )

            category = first_existing_value(
                row,
                [
                    "category",
                    "job_category"
                ]
            )

            seniority = first_existing_value(
                row,
                [
                    "seniority",
                    "experience_level"
                ]
            )

            language = first_existing_value(
                row,
                [
                    "job_language",
                    "language"
                ]
            )

            salary = first_existing_value(
                row,
                [
                    "salary",
                    "salary_range"
                ]
            )

            contract_type = first_existing_value(
                row,
                [
                    "contract_types",
                    "contract_type",
                    "work_arrangement"
                ]
            )

            posted_at = first_existing_value(
                row,
                [
                    "posted_at",
                    "first_seen_at",
                    "date"
                ]
            )

            # Ignorer les offres sans titre
            if not title:
                continue

            # ---------------------------------------------
            # Classification
            # ---------------------------------------------

            country = classify_country(
                location,
                location_data
            )

            offer_type = classify_offer_type(title)

            # ---------------------------------------------
            # Source et identifiant
            # ---------------------------------------------

            source_dataset = file_path.name

            job_id = generate_job_id(
                source_dataset,
                title,
                company,
                location,
                url
            )

            # ---------------------------------------------
            # Ajouter l'offre au dataset unifié
            # ---------------------------------------------

            all_jobs.append({

                "job_id": job_id,

                "title": title,

                "company": company,

                "company_domain": company_domain,

                "location": location,

                "location_data": location_data,

                "country": country,

                "description": description,

                "url": url,

                "category": category,

                "seniority": seniority,

                "language": language,

                "salary": salary,

                "contract_type": contract_type,

                "posted_at": posted_at,

                "offer_type": offer_type,

                "source_dataset": source_dataset
            })

    if not all_jobs:

        print("Aucune offre trouvée.")
        return

    jobs_df = pd.DataFrame(all_jobs)

    # ---------------------------------------------
    # Nettoyage des colonnes textuelles
    # ---------------------------------------------

    text_columns = [
        "title",
        "company",
        "company_domain",
        "location",
        "location_data",
        "country",
        "description",
        "url",
        "category",
        "seniority",
        "language",
        "salary",
        "contract_type",
        "posted_at",
        "offer_type",
        "source_dataset"
    ]

    for column in text_columns:

        jobs_df[column] = jobs_df[column].apply(clean_text)

    jobs_df = jobs_df.replace("", pd.NA)

    # ---------------------------------------------
    # Déduplication
    # ---------------------------------------------

    before_deduplication = len(jobs_df)

    # Déduplication par URL
    has_url = jobs_df["url"].notna()

    jobs_with_url = jobs_df[has_url].drop_duplicates(
        subset=["url"],
        keep="first"
    )

    # Déduplication par titre, entreprise et localisation
    # pour les offres sans URL
    jobs_without_url = jobs_df[~has_url].drop_duplicates(
        subset=[
            "title",
            "company",
            "location"
        ],
        keep="first"
    )

    jobs_df = pd.concat(
        [
            jobs_with_url,
            jobs_without_url
        ],
        ignore_index=True
    )

    removed_duplicates = (
        before_deduplication - len(jobs_df)
    )

    # ---------------------------------------------
    # Sauvegarde du dataset nettoyé
    # ---------------------------------------------

    jobs_df.to_csv(
        JOBS_OUTPUT,
        index=False,
        encoding="utf-8-sig"
    )

    # ---------------------------------------------
    # Rapport de nettoyage
    # ---------------------------------------------

    report = {

        "total_before_deduplication": int(
            before_deduplication
        ),

        "total_after_cleaning": int(
            len(jobs_df)
        ),

        "duplicates_removed": int(
            removed_duplicates
        ),

        "missing_titles": int(
            jobs_df["title"].isna().sum()
        ),

        "missing_companies": int(
            jobs_df["company"].isna().sum()
        ),

        "available_company_domains": int(
            jobs_df["company_domain"].notna().sum()
        ),

        "missing_descriptions": int(
            jobs_df["description"].isna().sum()
        ),

        "country_distribution": {
            str(key): int(value)
            for key, value in
            jobs_df["country"].value_counts().items()
        },

        "offer_type_distribution": {
            str(key): int(value)
            for key, value in
            jobs_df["offer_type"].value_counts().items()
        },

        "source_distribution": {
            str(key): int(value)
            for key, value in
            jobs_df["source_dataset"].value_counts().items()
        }
    }

    report_path = (
        REPORTS_DIR / "jobs_cleaning_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # ---------------------------------------------
    # Affichage des résultats
    # ---------------------------------------------

    print("\n--- Résultat du nettoyage ---")

    print(
        f"Avant déduplication : {before_deduplication}"
    )

    print(
        f"Après cleaning : {len(jobs_df)}"
    )

    print(
        f"Doublons retirés : {removed_duplicates}"
    )

    print("\nRépartition des pays :")

    print(
        jobs_df["country"].value_counts()
    )

    print("\nRépartition emploi/stage :")

    print(
        jobs_df["offer_type"].value_counts()
    )

    print("\nRépartition par dataset :")

    print(
        jobs_df["source_dataset"].value_counts()
    )

    print("\nFichier créé :", JOBS_OUTPUT)

    print("Rapport créé :", report_path)


# =========================================================
# 7. PDF TEXT EXTRACTION
# =========================================================

def extract_text_from_pdf(file_path):
    """Extraire le texte d'un PDF, avec OCR si nécessaire."""

    text = ""

    try:

        with fitz.open(file_path) as pdf:

            pages_text = []

            for page in pdf:

                page_text = page.get_text("text")

                pages_text.append(page_text)

            text = "\n".join(pages_text)

    except Exception as error:

        print(
            f"Erreur PDF {file_path.name} : {error}"
        )

    # OCR si le PDF est scanné ou contient peu de texte
    if len(clean_text(text)) < 50:

        try:

            with fitz.open(file_path) as pdf:

                ocr_pages = []

                for page in pdf:

                    pix = page.get_pixmap(dpi=200)

                    image = Image.frombytes(
                        "RGB",
                        [pix.width, pix.height],
                        pix.samples
                    )

                    page_text = pytesseract.image_to_string(
                        image,
                        lang="eng+fra"
                    )

                    ocr_pages.append(page_text)

                text = "\n".join(ocr_pages)

        except Exception as error:

            print(
                f"Erreur OCR PDF {file_path.name} : {error}"
            )

    return clean_text(text)


# =========================================================
# 8. DOCX TEXT EXTRACTION
# =========================================================

def extract_text_from_docx(file_path):
    """Extraire le texte d'un document DOCX."""

    try:

        document = Document(file_path)

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
        ]

        return clean_text(
            "\n".join(paragraphs)
        )

    except Exception as error:

        print(
            f"Erreur DOCX {file_path.name} : {error}"
        )

        return ""


# =========================================================
# 9. IMAGE OCR
# =========================================================

def extract_text_from_image(file_path):
    """Extraire le texte d'une image avec OCR."""

    try:

        image = Image.open(file_path)

        text = pytesseract.image_to_string(
            image,
            lang="eng+fra"
        )

        return clean_text(text)

    except Exception as error:

        print(
            f"Erreur image {file_path.name} : {error}"
        )

        return ""


# =========================================================
# 10. CV TEXT EXTRACTION
# =========================================================

def extract_cv_text(file_path):
    """Choisir la méthode selon le format du CV."""

    extension = file_path.suffix.lower()

    if extension == ".pdf":

        return extract_text_from_pdf(file_path)

    elif extension == ".docx":

        return extract_text_from_docx(file_path)

    elif extension in [".jpg", ".jpeg", ".png"]:

        return extract_text_from_image(file_path)

    return ""


# =========================================================
# 11. CV DATA CLEANING
# =========================================================

def clean_cvs():

    print("\n========== CV CLEANING ==========")

    cv_records = []

    supported_extensions = [
        ".pdf",
        ".docx",
        ".jpg",
        ".jpeg",
        ".png"
    ]

    if not RAW_CV_DIR.exists():

        print(
            f"Dossier CV introuvable : {RAW_CV_DIR}"
        )

        return

    cv_files = [

        file_path

        for file_path in RAW_CV_DIR.rglob("*")

        if file_path.is_file()
        and file_path.suffix.lower() in supported_extensions
    ]

    print(
        f"Nombre de CV trouvés : {len(cv_files)}"
    )

    for file_path in cv_files:

        text = extract_cv_text(file_path)

        status = (
            "success" if text else "failed"
        )

        relative_path = str(
            file_path.relative_to(RAW_CV_DIR)
        )

        cv_id = hashlib.sha256(
            relative_path.encode("utf-8")
        ).hexdigest()[:16]

        cv_records.append({

            "cv_id": cv_id,

            "file_name": file_path.name,

            "file_format": file_path.suffix.lower(),

            "extracted_text": text,

            "text_length": len(text),

            "extraction_status": status
        })

    cv_df = pd.DataFrame(cv_records)

    cv_df.to_csv(
        CV_OUTPUT,
        index=False,
        encoding="utf-8-sig"
    )

    # Rapport CV
    report = {

        "total_cvs": int(len(cv_df)),

        "successful_extractions": int(
            (cv_df["extraction_status"] == "success").sum()
        ),

        "failed_extractions": int(
            (cv_df["extraction_status"] == "failed").sum()
        ),

        "empty_texts": int(
            (cv_df["text_length"] == 0).sum()
        ),

        "average_text_length": (
            round(float(cv_df["text_length"].mean()), 2)
            if len(cv_df)
            else 0
        )
    }

    report_path = (
        REPORTS_DIR / "cv_cleaning_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n--- Résultat extraction CV ---")

    print(
        cv_df["extraction_status"].value_counts()
    )

    print("\nLongueur des textes :")

    print(
        cv_df["text_length"].describe()
    )

    print("\nFichier créé :", CV_OUTPUT)

    print("Rapport créé :", report_path)


# =========================================================
# 12. MAIN
# =========================================================

if __name__ == "__main__":

    clean_jobs()

    clean_cvs()

    print(
        "\n========== CLEANING TERMINÉ =========="
    )
