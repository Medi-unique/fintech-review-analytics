"""
Clean and preprocess scraped Google Play review data.

Steps: deduplicate, drop missing review/rating, normalize dates, validate ratings.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.config import CLEAN_REVIEWS_PATH, SOURCE_LABEL

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = ["review", "rating", "date", "bank", "source"]


def _ensure_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure required columns exist; map common alternate names."""
    out = df.copy()
    rename_map = {
        "content": "review",
        "score": "rating",
        "at": "date",
        "bank_name": "bank",
    }
    out = out.rename(columns={k: v for k, v in rename_map.items() if k in out.columns})
    missing = [c for c in REQUIRED_COLUMNS if c not in out.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return out


def preprocess_reviews(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Clean review dataset.

    Returns cleaned DataFrame and a stats dict documenting transformations.
    """
    stats: dict = {"initial_rows": len(df)}
    out = _ensure_columns(df)

    # Strip whitespace on text fields
    out["review"] = out["review"].astype(str).str.strip()
    out["bank"] = out["bank"].astype(str).str.strip()

    # Drop rows missing review text or rating
    missing_review = out["review"].isna() | (out["review"] == "") | (out["review"] == "nan")
    missing_rating = out["rating"].isna()
    stats["dropped_missing_review"] = int(missing_review.sum())
    stats["dropped_missing_rating"] = int(missing_rating.sum())
    out = out[~(missing_review | missing_rating)].copy()

    # Normalize dates to YYYY-MM-DD
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    invalid_dates = out["date"].isna()
    stats["dropped_invalid_date"] = int(invalid_dates.sum())
    out = out[~invalid_dates].copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")

    # Validate ratings 1-5
    out["rating"] = pd.to_numeric(out["rating"], errors="coerce")
    invalid_rating = out["rating"].isna() | (out["rating"] < 1) | (out["rating"] > 5)
    stats["dropped_invalid_rating"] = int(invalid_rating.sum())
    out = out[~invalid_rating].copy()
    out["rating"] = out["rating"].astype(int)

    # Ensure source column
    out["source"] = out["source"].fillna(SOURCE_LABEL)

    # Remove duplicates
    before_dedup = len(out)
    out = out.drop_duplicates(subset=["review", "date", "bank"], keep="first")
    stats["duplicates_removed"] = before_dedup - len(out)

    # Stable review_id for downstream analysis
    out = out.reset_index(drop=True)
    out.insert(0, "review_id", out.index + 1)

    stats["final_rows"] = len(out)
    stats["missing_data_pct"] = round(
        100
        * (
            stats["dropped_missing_review"]
            + stats["dropped_missing_rating"]
            + stats["dropped_invalid_date"]
            + stats["dropped_invalid_rating"]
        )
        / max(stats["initial_rows"], 1),
        2,
    )

    logger.info("Preprocessing complete: %s -> %s rows", stats["initial_rows"], stats["final_rows"])
    logger.info("Stats: %s", stats)
    return out, stats


def load_and_preprocess(
    input_path: Path,
    output_path: Path | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Load CSV, preprocess, and optionally save cleaned output."""
    df = pd.read_csv(input_path)
    cleaned, stats = preprocess_reviews(df)
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cleaned.to_csv(output_path, index=False)
        logger.info("Saved cleaned reviews to %s", output_path)
    return cleaned, stats


if __name__ == "__main__":
    from src.config import RAW_REVIEWS_PATH

    load_and_preprocess(RAW_REVIEWS_PATH, CLEAN_REVIEWS_PATH)
