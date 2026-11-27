from pathlib import Path
import argparse
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_FILE = BASE_DIR / "data" / "raw" / "job_postings" / "morocco_jobs_sample.csv"

def read_csv(path):
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, sep=None, engine="python")
        except Exception:
            pass
    raise RuntimeError("Impossible de lire le CSV.")

def main():
    parser = argparse.ArgumentParser(description="Audit des colonnes de localisation.")
    parser.add_argument("--file", default=str(DEFAULT_FILE))
    args = parser.parse_args()
    path = Path(args.file)
    df = read_csv(path)

    print("=" * 60)
    print("AUDIT GEOGRAPHIQUE")
    print("=" * 60)
    candidates = [c for c in df.columns if any(k in c.lower() for k in
                  ["location", "city", "country", "region", "ville", "pays"])]
    print("\nColonnes géographiques détectées :", candidates)

    for col in candidates:
        print(f"\n--- {col} ---")
        print("Valeurs manquantes :", int(df[col].isna().sum()))
        print("Valeurs uniques :", int(df[col].nunique()))
        print("Top 20 :")
        print(df[col].fillna("Non renseigné").value_counts().head(20).to_string())

    morocco_pattern = r"morocco|maroc|casablanca|rabat|marrakech|marrakesh|tanger|tangier|fes|fès|agadir|meknes|meknès|oujda|kenitra|kénitra"
    location_cols = [c for c in candidates if any(k in c.lower() for k in
                      ["location", "city", "country", "region", "ville", "pays"])]
    if location_cols:
        mask = pd.Series(False, index=df.index)
        for col in location_cols:
            mask |= df[col].fillna("").astype(str).str.contains(morocco_pattern, case=False, regex=True)
        subset = df[mask]
        print("\nOffres potentiellement marocaines :", len(subset), "/", len(df))
        title_col = next((c for c in ["Job Opening Title", "Title", "title", "job_title"] if c in df.columns), None)
        show_cols = ([title_col] if title_col else []) + location_cols
        print(subset[show_cols].head(25).to_string(index=False))
    else:
        print("\nAucune colonne géographique reconnue.")

if __name__ == "__main__":
    main()
