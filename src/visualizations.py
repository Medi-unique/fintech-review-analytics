"""
Stakeholder-ready visualizations for fintech review analytics.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.config import PROJECT_ROOT
from src.themes import extract_top_keywords_per_bank

OUTPUT_DIR = PROJECT_ROOT / "reports" / "figures"
sns.set_theme(style="whitegrid")


def _save(fig: plt.Figure, name: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_sentiment_distribution(df: pd.DataFrame) -> Path:
    """Stacked bar: sentiment % by bank."""
    if "sentiment_label" not in df.columns:
        raise ValueError("DataFrame must include sentiment_label")

    counts = (
        df.groupby(["bank", "sentiment_label"])
        .size()
        .reset_index(name="count")
    )
    totals = counts.groupby("bank")["count"].transform("sum")
    counts["pct"] = 100 * counts["count"] / totals

    pivot = counts.pivot(index="bank", columns="sentiment_label", values="pct").fillna(0)
    fig, ax = plt.subplots(figsize=(10, 6))
    pivot.plot(kind="bar", stacked=True, ax=ax, colormap="RdYlGn")
    ax.set_title("Sentiment Distribution by Bank")
    ax.set_ylabel("Percentage (%)")
    ax.set_xlabel("Bank")
    ax.legend(title="Sentiment", bbox_to_anchor=(1.02, 1))
    plt.xticks(rotation=15, ha="right")
    return _save(fig, "sentiment_distribution_by_bank.png")


def plot_rating_distribution(df: pd.DataFrame) -> Path:
    """Box plot of ratings per bank."""
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.boxplot(data=df, x="bank", y="rating", hue="bank", ax=ax, palette="Blues", legend=False)
    ax.set_title("Rating Distribution per Bank")
    ax.set_ylabel("Star Rating (1-5)")
    ax.set_xlabel("Bank")
    plt.xticks(rotation=15, ha="right")
    return _save(fig, "rating_distribution_per_bank.png")


def plot_top_keywords(df: pd.DataFrame, top_n: int = 10) -> Path:
    """Horizontal bar charts of top keywords per bank."""
    keywords = extract_top_keywords_per_bank(df, top_n=top_n)
    banks = list(keywords.keys())
    fig, axes = plt.subplots(1, len(banks), figsize=(5 * len(banks), 6))
    if len(banks) == 1:
        axes = [axes]

    for ax, bank in zip(axes, banks):
        terms = keywords[bank][:top_n]
        if not terms:
            ax.set_title(f"{bank}\n(no terms)")
            continue
        labels = [t[0] for t in terms][::-1]
        scores = [t[1] for t in terms][::-1]
        ax.barh(labels, scores, color="steelblue")
        ax.set_title(bank)
        ax.set_xlabel("TF-IDF score")

    fig.suptitle("Top Keywords per Bank", fontsize=14)
    fig.tight_layout()
    return _save(fig, "top_keywords_per_bank.png")


def plot_sentiment_trend(df: pd.DataFrame) -> Path:
    """Line chart: monthly mean sentiment score by bank."""
    if "sentiment_score" not in df.columns:
        raise ValueError("DataFrame must include sentiment_score")

    trend_df = df.copy()
    trend_df["month"] = pd.to_datetime(trend_df["date"]).dt.to_period("M").astype(str)
    monthly = (
        trend_df.groupby(["month", "bank"])["sentiment_score"]
        .mean()
        .reset_index()
    )

    fig, ax = plt.subplots(figsize=(12, 6))
    for bank in monthly["bank"].unique():
        subset = monthly[monthly["bank"] == bank]
        ax.plot(subset["month"], subset["sentiment_score"], marker="o", label=bank)
    ax.set_title("Sentiment Trend Over Time")
    ax.set_ylabel("Mean Sentiment Score")
    ax.set_xlabel("Month")
    ax.legend()
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    return _save(fig, "sentiment_trend_over_time.png")


def plot_theme_frequency(df: pd.DataFrame) -> Path:
    """Horizontal bar: theme counts per bank (faceted)."""
    if "identified_theme" not in df.columns:
        raise ValueError("DataFrame must include identified_theme")

    theme_counts = (
        df.groupby(["bank", "identified_theme"])
        .size()
        .reset_index(name="count")
    )
    fig, ax = plt.subplots(figsize=(12, 7))
    sns.barplot(
        data=theme_counts,
        y="identified_theme",
        x="count",
        hue="bank",
        ax=ax,
    )
    ax.set_title("Theme Frequency by Bank")
    ax.set_xlabel("Review Count")
    return _save(fig, "theme_frequency_by_bank.png")


def generate_all_plots(df: pd.DataFrame) -> list[Path]:
    """Generate all standard visualizations."""
    paths = [
        plot_sentiment_distribution(df),
        plot_rating_distribution(df),
        plot_top_keywords(df),
        plot_sentiment_trend(df),
        plot_theme_frequency(df),
    ]
    return paths
