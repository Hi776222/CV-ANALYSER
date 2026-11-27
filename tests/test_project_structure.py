from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_expected_top_level_directories_exist():
    for name in ["frontend", "backend", "ml_package", "bigdata", "data", "tests"]:
        assert (ROOT / name).is_dir()
