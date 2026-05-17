"""
Sentiment classification using DistilBERT (SST-2 fine-tuned).

Maps model labels to positive/negative/neutral with confidence scores.
"""

from __future__ import annotations

import logging
from typing import Iterable

import pandas as pd

logger = logging.getLogger(__name__)

MODEL_NAME = "distilbert-base-uncased-finetuned-sst-2-english"
BATCH_SIZE = 32


def _load_pipeline():
    from transformers import pipeline

    return pipeline(
        "sentiment-analysis",
        model=MODEL_NAME,
        truncation=True,
        max_length=512,
        device=-1,
    )


def _to_label(result: dict, rating: int | None) -> tuple[str, float]:
    """
    Convert HuggingFace output to label + score.
    Neutral when confidence is borderline and contradicts star rating.
    """
    raw_label = result["label"].upper()
    score = float(result["score"])
    label = "positive" if raw_label == "POSITIVE" else "negative"

    if rating is not None and 0.55 <= score <= 0.65:
        if rating >= 4 and label == "negative":
            return "neutral", score
        if rating <= 2 and label == "positive":
            return "neutral", score

    return label, score


def analyze_sentiment(
    texts: Iterable[str],
    ratings: Iterable[int | None] | None = None,
    batch_size: int = BATCH_SIZE,
) -> pd.DataFrame:
    """Run batched sentiment inference."""
    text_list = list(texts)
    rating_list = list(ratings) if ratings is not None else [None] * len(text_list)

    clf = _load_pipeline()
    labels: list[str] = []
    scores: list[float] = []

    for start in range(0, len(text_list), batch_size):
        batch = text_list[start : start + batch_size]
        batch_ratings = rating_list[start : start + batch_size]
        results = clf(batch)
        for res, rating in zip(results, batch_ratings):
            label, score = _to_label(res, rating)
            labels.append(label)
            scores.append(score)
        logger.info("Processed %s / %s reviews", min(start + batch_size, len(text_list)), len(text_list))

    return pd.DataFrame({"sentiment_label": labels, "sentiment_score": scores})


def add_sentiment_to_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """Add sentiment columns to review DataFrame."""
    out = df.copy()
    sentiment = analyze_sentiment(out["review"].tolist(), out["rating"].tolist())
    out["sentiment_label"] = sentiment["sentiment_label"]
    out["sentiment_score"] = sentiment["sentiment_score"]
    return out


def aggregate_sentiment_by_bank(df: pd.DataFrame) -> pd.DataFrame:
    """Mean sentiment score and label counts per bank."""
    agg = (
        df.groupby("bank")
        .agg(
            mean_sentiment_score=("sentiment_score", "mean"),
            mean_rating=("rating", "mean"),
            review_count=("review_id", "count"),
        )
        .reset_index()
    )
    label_pivot = (
        df.groupby(["bank", "sentiment_label"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    return agg.merge(label_pivot, on="bank", how="left")


def aggregate_sentiment_by_rating(df: pd.DataFrame) -> pd.DataFrame:
    """Mean sentiment score per star rating."""
    return (
        df.groupby("rating")
        .agg(mean_sentiment_score=("sentiment_score", "mean"), count=("review_id", "count"))
        .reset_index()
    )
