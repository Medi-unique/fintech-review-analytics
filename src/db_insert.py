"""
Insert cleaned and analyzed reviews into PostgreSQL.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_batch

from src.config import ANALYZED_REVIEWS_PATH, BANK_APPS, CLEAN_REVIEWS_PATH

load_dotenv()
logger = logging.getLogger(__name__)


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "bank_reviews"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASS", ""),
    )


def ensure_banks(cursor) -> dict[str, int]:
    """Return mapping bank_name -> bank_id."""
    bank_id_map: dict[str, int] = {}
    for meta in BANK_APPS.values():
        cursor.execute(
            """
            INSERT INTO banks (bank_name, app_name)
            VALUES (%s, %s)
            ON CONFLICT (bank_name) DO UPDATE SET app_name = EXCLUDED.app_name
            RETURNING bank_id
            """,
            (meta["bank_name"], meta["app_name"]),
        )
        bank_id_map[meta["bank_name"]] = cursor.fetchone()[0]
    return bank_id_map


def insert_reviews(df: pd.DataFrame, conn) -> int:
    """Bulk insert reviews; returns rows inserted."""
    with conn.cursor() as cur:
        bank_id_map = ensure_banks(cur)
        rows = []
        for _, row in df.iterrows():
            bank_name = row["bank"]
            bank_id = bank_id_map.get(bank_name)
            if bank_id is None:
                logger.warning("Skipping unknown bank: %s", bank_name)
                continue
            rows.append(
                (
                    bank_id,
                    row.get("review") or row.get("review_text"),
                    int(row["rating"]),
                    row["date"] if "date" in row else row.get("review_date"),
                    row.get("sentiment_label"),
                    float(row["sentiment_score"]) if pd.notna(row.get("sentiment_score")) else None,
                    row.get("identified_theme"),
                    row.get("source", "Google Play"),
                )
            )

        sql = """
            INSERT INTO reviews (
                bank_id, review_text, rating, review_date,
                sentiment_label, sentiment_score, identified_theme, source
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (bank_id, review_text, review_date) DO NOTHING
        """
        execute_batch(cur, sql, rows, page_size=500)
        conn.commit()
        return len(rows)


def run_verification_queries(conn) -> dict:
    """Run integrity checks and return results."""
    queries = {
        "count_per_bank": """
            SELECT b.bank_name, COUNT(r.review_id) AS review_count
            FROM banks b
            LEFT JOIN reviews r ON b.bank_id = r.bank_id
            GROUP BY b.bank_name
            ORDER BY b.bank_name
        """,
        "avg_rating_per_bank": """
            SELECT b.bank_name, ROUND(AVG(r.rating)::numeric, 2) AS avg_rating
            FROM banks b
            JOIN reviews r ON b.bank_id = r.bank_id
            GROUP BY b.bank_name
        """,
        "null_check": """
            SELECT COUNT(*) AS null_sentiment_count
            FROM reviews
            WHERE sentiment_label IS NULL OR sentiment_score IS NULL
        """,
    }
    results = {}
    with conn.cursor() as cur:
        for name, sql in queries.items():
            cur.execute(sql)
            if name == "null_check":
                results[name] = cur.fetchone()[0]
            else:
                results[name] = cur.fetchall()
    return results


def load_and_insert(csv_path: Path | None = None) -> dict:
    path = csv_path or ANALYZED_REVIEWS_PATH
    if not path.exists():
        path = CLEAN_REVIEWS_PATH
    df = pd.read_csv(path)
    conn = get_connection()
    try:
        inserted = insert_reviews(df, conn)
        verification = run_verification_queries(conn)
        return {"inserted": inserted, "verification": verification}
    finally:
        conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = load_and_insert()
    logger.info("Insert result: %s", result)
