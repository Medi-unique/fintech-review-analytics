"""
Thematic analysis: TF-IDF keyword extraction and rule-based theme assignment.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, List, Tuple

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)

# Business-relevant themes and associated keyword triggers
THEME_KEYWORDS: Dict[str, List[str]] = {
    "Account Access": [
        "login",
        "otp",
        "password",
        "pin",
        "fingerprint",
        "verify",
        "authentication",
        "access",
        "locked",
    ],
    "Transaction Performance": [
        "transfer",
        "slow",
        "pending",
        "fail",
        "transaction",
        "payment",
        "delay",
        "loading",
        "timeout",
    ],
    "UI & Design": [
        "interface",
        "design",
        "ui",
        "easy",
        "simple",
        "update",
        "layout",
        "navigation",
        "screen",
    ],
    "Customer Support": [
        "support",
        "customer",
        "service",
        "call",
        "agent",
        "help",
        "response",
        "branch",
    ],
    "Feature Requests": [
        "feature",
        "add",
        "need",
        "request",
        "budget",
        "wish",
        "improve",
        "option",
        "include",
    ],
}

DEFAULT_THEME = "General Feedback"


def preprocess_text(text: str) -> str:
    """Lowercase, remove punctuation, collapse whitespace."""
    text = str(text).lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def assign_theme(review_text: str) -> str:
    """Assign theme by keyword overlap (first match wins by theme order)."""
    normalized = preprocess_text(review_text)
    tokens = set(normalized.split())
    best_theme = DEFAULT_THEME
    best_hits = 0
    for theme, keywords in THEME_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in tokens or kw in normalized)
        if hits > best_hits:
            best_hits = hits
            best_theme = theme
    return best_theme


def _review_column(df: pd.DataFrame) -> str:
    if "review" in df.columns:
        return "review"
    if "review_text" in df.columns:
        return "review_text"
    raise ValueError("DataFrame must have 'review' or 'review_text' column")


def extract_top_keywords_per_bank(
    df: pd.DataFrame,
    top_n: int = 15,
) -> Dict[str, List[Tuple[str, float]]]:
    """TF-IDF top terms per bank."""
    col = _review_column(df)
    results: Dict[str, List[Tuple[str, float]]] = {}
    for bank in df["bank"].unique():
        texts = df.loc[df["bank"] == bank, col].apply(preprocess_text).tolist()
        if not texts:
            results[bank] = []
            continue
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=500,
            stop_words="english",
            min_df=2,
        )
        matrix = vectorizer.fit_transform(texts)
        scores = matrix.mean(axis=0).A1
        terms = vectorizer.get_feature_names_out()
        ranked = sorted(zip(terms, scores), key=lambda x: x[1], reverse=True)[:top_n]
        results[bank] = [(t, float(s)) for t, s in ranked]
    return results


def add_themes_to_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """Add identified_theme column."""
    out = df.copy()
    col = _review_column(out)
    out["identified_theme"] = out[col].apply(assign_theme)
    return out


def theme_summary_per_bank(df: pd.DataFrame) -> pd.DataFrame:
    """Count reviews per bank and theme."""
    return (
        df.groupby(["bank", "identified_theme"])
        .size()
        .reset_index(name="count")
        .sort_values(["bank", "count"], ascending=[True, False])
    )
