#!/usr/bin/env python3
"""CLI: run sentiment and thematic analysis on clean reviews."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from src.config import ANALYZED_REVIEWS_PATH, CLEAN_REVIEWS_PATH
from src.sentiment import add_sentiment_to_reviews, aggregate_sentiment_by_bank, aggregate_sentiment_by_rating
from src.themes import add_themes_to_reviews, extract_top_keywords_per_bank, theme_summary_per_bank


def main() -> None:
    df = pd.read_csv(CLEAN_REVIEWS_PATH)
    print(f"Loaded {len(df)} reviews from {CLEAN_REVIEWS_PATH}")

    df = add_sentiment_to_reviews(df)
    df = add_themes_to_reviews(df)

    output_cols = [
        "review_id",
        "review",
        "rating",
        "date",
        "bank",
        "source",
        "sentiment_label",
        "sentiment_score",
        "identified_theme",
    ]
    out = df[output_cols].rename(columns={"review": "review_text"})
    ANALYZED_REVIEWS_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(ANALYZED_REVIEWS_PATH, index=False)
    print(f"Saved analyzed reviews to {ANALYZED_REVIEWS_PATH}")

    print("\n--- Sentiment by bank ---")
    print(aggregate_sentiment_by_bank(df).to_string(index=False))
    print("\n--- Sentiment by rating ---")
    print(aggregate_sentiment_by_rating(df).to_string(index=False))
    print("\n--- Theme summary ---")
    print(theme_summary_per_bank(df).to_string(index=False))
    print("\n--- Top keywords (sample) ---")
    for bank, kws in extract_top_keywords_per_bank(df, top_n=5).items():
        print(f"{bank}: {[k[0] for k in kws]}")


if __name__ == "__main__":
    main()
