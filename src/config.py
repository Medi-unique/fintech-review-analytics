"""Shared configuration for the fintech review analytics pipeline."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "raw"
RAW_REVIEWS_PATH = DATA_DIR / "raw_reviews.csv"
CLEAN_REVIEWS_PATH = DATA_DIR / "clean_reviews.csv"
ANALYZED_REVIEWS_PATH = DATA_DIR / "analyzed_reviews.csv"

# Google Play package IDs and display names
BANK_APPS = {
    "CBE": {
        "package_id": "com.combanketh.mobilebanking",
        "bank_name": "Commercial Bank of Ethiopia",
        "app_name": "Commercial Bank of Ethiopia Mobile",
    },
    "BOA": {
        "package_id": "com.boa.boaMobileBanking",
        "bank_name": "Bank of Abyssinia",
        "app_name": "Bank of Abyssinia Mobile Banking",
    },
    "Dashen": {
        "package_id": "com.dashen.dashensuperapp",
        "bank_name": "Dashen Bank",
        "app_name": "Dashen Bank Super App",
    },
}

MIN_REVIEWS_PER_BANK = 400
REVIEWS_PER_REQUEST = 200
MAX_RETRIES = 5
SOURCE_LABEL = "Google Play"
