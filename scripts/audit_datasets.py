from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RESUMES_DIR = BASE_DIR / "data" / "raw" / "resumes"
JOBS_DIR = BASE_DIR / "data" / "raw" / "job_postings"

def audit_resumes():
    print("\n===== AUDIT DES CV =====")
    if not RESUMES_DIR.exists():
        print(f"Dossier introuvable : {RESUMES_DIR}")
        return
    files = [p for p in RESUMES_DIR.rglob("*") if p.is_file()]
    print("Nombre total de fichiers :", len(files))
    counts = {}
    for p in files:
        ext = p.suffix.lower() or "[sans extension]"
        counts[ext] = counts.get(ext, 0) + 1
    print("Répartition par format :")
    for ext, count in sorted(counts.items()):
        print(f"{ext} : {count}")

def audit_job_csv():
    print("\n===== AUDIT DES OFFRES =====")
    if not JOBS_DIR.exists():
        print(f"Dossier introuvable : {JOBS_DIR}")
        return
    csv_files = sorted(JOBS_DIR.glob("*.csv"))
    if not csv_files:
        print(f"Aucun fichier CSV trouvé dans {JOBS_DIR}")
        return

    for path in csv_files:
        print(f"\nFichier : {path.name}")
        df = None
        used_encoding = None
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                df = pd.read_csv(path, encoding=encoding, sep=None, engine="python")
                used_encoding = encoding
                break
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue
        if df is None:
            print("Impossible de lire ce CSV automatiquement.")
            continue
        print("Encodage utilisé :", used_encoding)
        print("Nombre de lignes :", len(df))
        print("Nombre de colonnes :", len(df.columns))
        print("Colonnes :")
        for col in df.columns:
            print("-", col)

if __name__ == "__main__":
    audit_resumes()
    audit_job_csv()
