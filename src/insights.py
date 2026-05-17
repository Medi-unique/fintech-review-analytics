"""
Generate bank-specific insights and product recommendations from analyzed reviews.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from src.themes import THEME_KEYWORDS, extract_top_keywords_per_bank


def _top_theme(df: pd.DataFrame, bank: str, sentiment: str | None = None) -> str:
    subset = df[df["bank"] == bank]
    if sentiment:
        subset = subset[subset["sentiment_label"] == sentiment]
    if subset.empty:
        return "N/A"
    counts = subset.groupby("identified_theme").size().sort_values(ascending=False)
    # Prefer non-general themes for actionable insights
    for theme in counts.index:
        if theme != "General Feedback":
            return theme
    return counts.index[0]


def _keyword_evidence(df: pd.DataFrame, bank: str, pattern: str, limit: int = 2) -> list[str]:
    subset = df[df["bank"] == bank]
    text_col = "review" if "review" in subset.columns else "review_text"
    matches = subset[subset[text_col].str.contains(pattern, case=False, regex=True, na=False)]
    samples = matches[text_col].head(limit).tolist()
    return [s[:120] + ("..." if len(s) > 120 else "") for s in samples]


def generate_bank_insights(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Per-bank drivers, pain points, and recommendations with evidence."""
    text_col = "review" if "review" in df.columns else "review_text"
    keywords_by_bank = extract_top_keywords_per_bank(df, top_n=8)
    insights: dict[str, dict[str, Any]] = {}

    bank_actions = {
        "Commercial Bank of Ethiopia": [
            "Launch a transfer performance initiative: instrument end-to-end latency and show real-time progress in-app.",
            "Expand biometric login and OTP fallback channels (SMS + email) to reduce Account Access friction.",
        ],
        "Bank of Abyssinia": [
            "Run a stability sprint focused on login, OTP delivery, and failed transfers before new feature releases.",
            "Publish a public status page and in-app incident banner when core banking services degrade.",
        ],
        "Dashen Bank": [
            "Prioritize a budgeting/financial wellness roadmap surfaced in the Super App home screen.",
            "Conduct peak-hour load testing on transfer APIs; set SLO alerts for p95 latency > 3 seconds.",
        ],
    }

    for bank in sorted(df["bank"].unique()):
        subset = df[df["bank"] == bank]
        positive = subset[subset["sentiment_label"] == "positive"]
        negative = subset[subset["sentiment_label"] == "negative"]

        avg_rating = round(subset["rating"].mean(), 2)
        pct_negative = round(100 * len(negative) / max(len(subset), 1), 1)
        pct_high_rating = round(100 * (subset["rating"] >= 4).mean(), 1)

        slow_count = int(
            subset[text_col].str.contains(r"slow|loading|pending|delay", case=False, regex=True, na=False).sum()
        )
        otp_count = int(
            subset[text_col].str.contains(r"otp|login|password|pin", case=False, regex=True, na=False).sum()
        )
        ui_count = int(subset["identified_theme"].eq("UI & Design").sum())

        top_pos_theme = _top_theme(df, bank, "positive")
        top_neg_theme = _top_theme(df, bank, "negative")
        top_kw = [k[0] for k in keywords_by_bank.get(bank, [])[:5]]

        slow_samples = _keyword_evidence(df, bank, r"slow|loading|pending")
        pos_samples = positive[text_col].head(1).tolist()

        insights[bank] = {
            "avg_rating": avg_rating,
            "pct_negative_sentiment": pct_negative,
            "review_count": len(subset),
            "top_keywords": top_kw,
            "satisfaction_drivers": [
                f"**UI & ease of use:** {ui_count} reviews tagged 'UI & Design'; top keywords include "
                f"{', '.join(top_kw[:3])}. "
                + (f'Example: "{pos_samples[0]}"' if pos_samples else ""),
                f"**Reliable core experience:** {pct_high_rating}% of reviews are 4–5 stars; dominant positive theme: "
                f"'{top_pos_theme}' ({len(positive)} positive reviews).",
            ],
            "pain_points": [
                f"**{top_neg_theme}:** Leading negative theme; {otp_count} reviews mention login/OTP/PIN issues.",
                f"**Transfer & performance:** {slow_count} reviews cite slow transfers, loading, or delays."
                + (f' Examples: "{slow_samples[0]}"' if slow_samples else ""),
            ],
            "recommendations": bank_actions.get(
                bank,
                [
                    "Optimize transaction performance with visible progress indicators.",
                    "Improve OTP and login reliability across channels.",
                ],
            ),
            "scenario_notes": {
                "slow_transfers_systemic": slow_count > 0,
                "feature_requests": int(subset["identified_theme"].eq("Feature Requests").sum()),
            },
        }

    return insights


def format_insights_report(insights: dict[str, dict[str, Any]]) -> str:
    """Format insights as markdown text."""
    lines = ["# Bank-Specific Insights & Recommendations\n"]
    for bank, data in insights.items():
        lines.append(f"## {bank}\n")
        lines.append(f"- **Average rating:** {data['avg_rating']}")
        lines.append(f"- **Reviews analyzed:** {data['review_count']}")
        lines.append(f"- **Negative sentiment:** {data['pct_negative_sentiment']}%")
        lines.append(f"- **Top keywords:** {', '.join(data['top_keywords'])}\n")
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
