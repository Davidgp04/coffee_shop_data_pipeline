from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
SILVER_VALIDATED_DIR = SILVER_DIR / "validated"
SILVER_QUARANTINE_DIR = SILVER_DIR / "quarantine"

GOLD_DIR = DATA_DIR / "gold"

SRC_DIR = PROJECT_ROOT / "src"


