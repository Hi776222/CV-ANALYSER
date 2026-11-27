from pathlib import Path
import argparse
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_FILE = BASE_DIR / "data" / "raw" / "job_postings" / "morocco_jobs_sample.csv"

def read_csv(path):
    last_error = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, sep=None, engine="python"), encoding
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"Impossible de lire le CSV : {last_error}")

def main():
    parser = argparse.ArgumentParser(description="Profiling d'un dataset d'offres d'emploi.")
    parser.add_argument("--file", default=str(DEFAULT_FILE), help="Chemin vers le CSV à analyser")
    args = parser.parse_args()
    path = Path(args.file)
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    df, encoding = read_csv(path)
    print("=" * 60)
    print("PROFILING DES OFFRES")
    print("=" * 60)
    print("Fichier :", path.name)
    print("Encodage :", encoding)
    print("Nombre d'offres :", len(df))
    print("Nombre de colonnes :", len(df.columns))

    print("\n1. COLONNES")
    for col in df.columns:
        print("-", col)

    print("\n2. VALEURS MANQUANTES")
    missing = df.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    if missing.empty:
        print("Aucune valeur manquante.")
    else:
        for col, count in missing.items():
            print(f"{col}: {count} ({count / len(df) * 100:.2f}%)")

    print("\n3. DOUBLONS")
    print("Doublons exacts :", int(df.duplicated().sum()))
    for candidate in ["Job URL", "Job Opening URL", "url", "URL", "apply_url", "link"]:
        if candidate in df.columns:
            print(f"URLs dupliquées ({candidate}) :", int(df[candidate].dropna().duplicated().sum()))
            break

    for col in ["Location", "City", "location", "city", "Category", "category",
                "Job Language", "language", "Contract Type", "contract_type",
                "Level", "level", "Seniority", "seniority"]:
        if col in df.columns:
            print(f"\n4. TOP VALEURS — {col}")
            print(df[col].fillna("Non renseigné").value_counts().head(15).to_string())

    print("\n5. EXEMPLES DE TITRES")
    title_col = next((c for c in ["Job Opening Title", "Title", "title", "job_title"] if c in df.columns), None)
    if title_col:
        for title in df[title_col].dropna().head(15):
            print("-", title)
    else:
        print("Colonne de titre non détectée automatiquement.")

if __name__ == "__main__":
    main()
