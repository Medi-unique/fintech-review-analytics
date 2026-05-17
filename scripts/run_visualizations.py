#!/usr/bin/env python3
"""CLI: generate insight visualizations."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from src.config import ANALYZED_REVIEWS_PATH, CLEAN_REVIEWS_PATH
from src.visualizations import generate_all_plots


def main() -> None:
    path = ANALYZED_REVIEWS_PATH if ANALYZED_REVIEWS_PATH.exists() else CLEAN_REVIEWS_PATH
    df = pd.read_csv(path)
    if "review_text" in df.columns and "review" not in df.columns:
        df = df.rename(columns={"review_text": "review"})
    paths = generate_all_plots(df)
    for p in paths:
        print(f"Saved: {p}")


if __name__ == "__main__":
    main()
