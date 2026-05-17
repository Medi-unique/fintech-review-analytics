"""
Generate bank-specific insights and product recommendations from analyzed reviews.
"""

from __future__ import annotations

from typing import Any

import pandas as pd


def _top_theme(df: pd.DataFrame, bank: str, sentiment: str | None = None) -> str:
    subset = df[df["bank"] == bank]
    if sentiment:
        subset = subset[subset["sentiment_label"] == sentiment]
    if subset.empty:
        return "N/A"
    return (
        subset.groupby("identified_theme")
        .size()
        .sort_values(ascending=False)
        .index[0]
    )


def generate_bank_insights(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Per-bank drivers, pain points, and recommendations."""
    insights: dict[str, dict[str, Any]] = {}

    for bank in df["bank"].unique():
        subset = df[df["bank"] == bank]
        positive = subset[subset["sentiment_label"] == "positive"]
        negative = subset[subset["sentiment_label"] == "negative"]

        avg_rating = round(subset["rating"].mean(), 2)
        pct_negative = round(100 * len(negative) / max(len(subset), 1), 1)

        slow_transfer_mentions = subset["review"].str.lower().str.contains(
            "slow|loading|pending|delay", regex=True, na=False
        ).sum()

        insights[bank] = {
            "avg_rating": avg_rating,
            "pct_negative_sentiment": pct_negative,
            "review_count": len(subset),
            "satisfaction_drivers": [
                f"Strong positive sentiment around '{_top_theme(df, bank, 'positive')}' "
                f"({len(positive)} positive reviews).",
                f"High ratings (4-5 stars) represent "
                f"{round(100 * (subset['rating'] >= 4).mean(), 1)}% of reviews.",
            ],
            "pain_points": [
                f"Recurring complaints in '{_top_theme(df, bank, 'negative')}' theme.",
                f"{slow_transfer_mentions} reviews mention slow transfers, loading, or delays.",
            ],
            "recommendations": [
                "Prioritize transaction performance: optimize transfer APIs and add progress indicators.",
                "Improve account access reliability: OTP delivery, login retries, and fingerprint auth.",
            ],
        }

    return insights


def format_insights_report(insights: dict[str, dict[str, Any]]) -> str:
    """Format insights as markdown text."""
    lines = ["# Bank-Specific Insights & Recommendations\n"]
    for bank, data in insights.items():
        lines.append(f"## {bank}\n")
        lines.append(f"- **Average rating:** {data['avg_rating']}")
        lines.append(f"- **Reviews analyzed:** {data['review_count']}")
        lines.append(f"- **Negative sentiment:** {data['pct_negative_sentiment']}%\n")
        lines.append("### Satisfaction drivers")
        for d in data["satisfaction_drivers"]:
            lines.append(f"- {d}")
        lines.append("\n### Pain points")
        for p in data["pain_points"]:
            lines.append(f"- {p}")
        lines.append("\n### Product recommendations")
        for r in data["recommendations"]:
            lines.append(f"- {r}")
        lines.append("")
    return "\n".join(lines)
