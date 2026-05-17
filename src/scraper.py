"""
Scrape Google Play Store reviews for Ethiopian bank mobile apps.

Uses google-play-scraper with pagination and exponential backoff on errors.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import pandas as pd
from google_play_scraper import Sort, reviews
from google_play_scraper.exceptions import NotFoundError

from src.config import (
    BANK_APPS,
    DATA_DIR,
    MAX_RETRIES,
    MIN_REVIEWS_PER_BANK,
    RAW_REVIEWS_PATH,
    REVIEWS_PER_REQUEST,
    SOURCE_LABEL,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def _fetch_batch(
    package_id: str,
    continuation_token: str | None,
    count: int,
) -> tuple[list[dict[str, Any]], str | None]:
    """Fetch one batch of reviews; retries with exponential backoff."""
    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES):
        try:
            result, token = reviews(
                package_id,
                lang="en",
                country="et",
                sort=Sort.NEWEST,
                count=count,
                continuation_token=continuation_token,
            )
            return result, token
        except NotFoundError:
            raise
        except Exception as exc:  # noqa: BLE001 - network/rate-limit variability
            last_error = exc
            wait = 2**attempt
            logger.warning(
                "Retry %s/%s for %s after error: %s. Waiting %ss.",
                attempt + 1,
                MAX_RETRIES,
                package_id,
                exc,
                wait,
            )
            time.sleep(wait)
    raise RuntimeError(f"Failed to fetch reviews for {package_id}") from last_error


def scrape_bank_reviews(
    bank_key: str,
    target_count: int = MIN_REVIEWS_PER_BANK,
) -> pd.DataFrame:
    """
    Scrape reviews for a single bank until target_count is reached or no more pages.

    Returns DataFrame with columns: review, rating, date, bank, source.
    """
    if bank_key not in BANK_APPS:
        raise ValueError(f"Unknown bank key: {bank_key}. Valid: {list(BANK_APPS)}")

    meta = BANK_APPS[bank_key]
    package_id = meta["package_id"]
    bank_label = meta["bank_name"]
    rows: list[dict[str, Any]] = []
    token: str | None = None

    logger.info("Scraping %s (%s)...", bank_label, package_id)

    while len(rows) < target_count:
        batch, token = _fetch_batch(package_id, token, REVIEWS_PER_REQUEST)
        if not batch:
            logger.warning("No more reviews returned for %s.", bank_label)
            break

        for item in batch:
            content = (item.get("content") or "").strip()
            if not content:
                continue
            rows.append(
                {
                    "review": content,
                    "rating": item.get("score"),
                    "date": item.get("at"),
                    "bank": bank_label,
                    "source": SOURCE_LABEL,
                }
            )

        logger.info("  %s: collected %s reviews so far.", bank_label, len(rows))
        if token is None:
            break
        time.sleep(1)

    df = pd.DataFrame(rows)
    if len(df) < target_count:
        logger.warning(
            "%s returned only %s reviews (target: %s). Document this limitation.",
            bank_label,
            len(df),
            target_count,
        )
    return df.head(target_count) if len(df) > target_count else df


def scrape_all_banks(target_per_bank: int = MIN_REVIEWS_PER_BANK) -> pd.DataFrame:
    """Scrape reviews for all configured banks and concatenate."""
    frames: list[pd.DataFrame] = []
    for bank_key in BANK_APPS:
        try:
            frames.append(scrape_bank_reviews(bank_key, target_per_bank))
        except NotFoundError as exc:
            logger.error("App not found for %s: %s", bank_key, exc)
            raise
    combined = pd.concat(frames, ignore_index=True)
    logger.info("Total reviews scraped: %s", len(combined))
    return combined


def save_raw_reviews(df: pd.DataFrame, path: Path | None = None) -> Path:
    """Persist raw scraped reviews to CSV."""
    out = path or RAW_REVIEWS_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    logger.info("Saved raw reviews to %s", out)
    return out


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    all_reviews = scrape_all_banks()
    save_raw_reviews(all_reviews)
