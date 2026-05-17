"""Unit tests for review preprocessing."""

import pandas as pd
import pytest

from src.preprocessor import preprocess_reviews


@pytest.fixture
def sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "review": [
                "Great app!",
                "Slow transfers",
                "",
                "Duplicate review",
                "Duplicate review",
                "Bad OTP",
            ],
            "rating": [5, 4, None, 2, 2, 1],
            "date": [
                "2024-01-15",
                "2024-02-20T10:00:00",
                "2024-03-01",
                "2024-04-01",
                "2024-04-01",
                "2024-05-10",
            ],
            "bank": ["CBE", "CBE", "BOA", "Dashen", "Dashen", "BOA"],
            "source": ["Google Play"] * 6,
        }
    )


def test_preprocess_drops_missing_and_duplicates(sample_raw_df: pd.DataFrame) -> None:
    cleaned, stats = preprocess_reviews(sample_raw_df)

    assert "review_id" in cleaned.columns
    assert stats["dropped_missing_review"] >= 1
    assert stats["dropped_missing_rating"] >= 1
    assert stats["duplicates_removed"] >= 1
    assert len(cleaned) >= 3
    assert cleaned["date"].str.match(r"^\d{4}-\d{2}-\d{2}$").all()


def test_preprocess_validates_ratings() -> None:
    df = pd.DataFrame(
        {
            "review": ["ok", "bad rating"],
            "rating": [3, 10],
            "date": ["2024-01-01", "2024-01-02"],
            "bank": ["CBE", "CBE"],
            "source": ["Google Play", "Google Play"],
        }
    )
    cleaned, stats = preprocess_reviews(df)
    assert len(cleaned) == 1
    assert stats["dropped_invalid_rating"] == 1


def test_preprocess_requires_columns() -> None:
    with pytest.raises(ValueError, match="Missing required columns"):
        preprocess_reviews(pd.DataFrame({"review": ["x"]}))
