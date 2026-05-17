#!/usr/bin/env python3
"""CLI: scrape all banks and preprocess into clean_reviews.csv."""

import sys
from pathlib import Path

# Allow running as script from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import CLEAN_REVIEWS_PATH, RAW_REVIEWS_PATH
from src.preprocessor import load_and_preprocess
from src.scraper import save_raw_reviews, scrape_all_banks


def main() -> None:
    raw = scrape_all_banks()
    save_raw_reviews(raw, RAW_REVIEWS_PATH)
    load_and_preprocess(RAW_REVIEWS_PATH, CLEAN_REVIEWS_PATH)
    print(f"Done. Clean data: {CLEAN_REVIEWS_PATH}")


if __name__ == "__main__":
    main()
