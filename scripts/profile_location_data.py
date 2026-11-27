from pathlib import Path
import argparse
import json
from collections import Counter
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

def parse_json(value):
    if pd.isna(value):
        return None
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None

def main():
    parser = argparse.ArgumentParser(description="Profiling des données géographiques JSON.")
    parser.add_argument("--file", default=str(DEFAULT_FILE))
    args = parser.parse_args()
    path = Path(args.file)
    df = read_csv(path)

    location_data_col = next((c for c in df.columns if c.lower() == "location data"), None)
    if not location_data_col:
        print("Aucune colonne 'Location Data' : ce dataset semble utiliser des colonnes simples de localisation.")
        print("Colonnes disponibles :", list(df.columns))
        return

    parsed = df[location_data_col].apply(parse_json)
    countries, cities = Counter(), Counter()
    invalid = 0
    for item in parsed:
        if item is None:
            invalid += 1
            continue
        items = item if isinstance(item, list) else [item]
        for loc in items:
            if isinstance(loc, dict):
                if loc.get("country"):
                    countries[str(loc["country"])] += 1
                if loc.get("city"):
                    cities[str(loc["city"])] += 1

    print("=" * 60)
    print("PROFILING DE LOCATION DATA")
    print("=" * 60)
    print("Lignes totales :", len(df))
    print("Valeurs JSON non interprétables :", invalid)
    print("\nTOP 20 PAYS")
    for name, count in countries.most_common(20):
        print(f"{name}: {count}")
    print("\nTOP 20 VILLES")
    for name, count in cities.most_common(20):
        print(f"{name}: {count}")

if __name__ == "__main__":
    main()
