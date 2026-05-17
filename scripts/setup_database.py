#!/usr/bin/env python3
"""
Create bank_reviews database, apply schema, insert analyzed reviews, run verification.

Uses .env credentials. Falls back to docker-compose defaults (postgres/postgres).
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.db_insert import insert_reviews, run_verification_queries  # noqa: E402
from src.config import ANALYZED_REVIEWS_PATH  # noqa: E402

import pandas as pd

load_dotenv(ROOT / ".env")
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

SCHEMA_PATH = ROOT / "src" / "schema_setup.sql"
VERIFICATION_REPORT = ROOT / "reports" / "db_verification.md"


def get_admin_connection(dbname: str = "postgres"):
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=dbname,
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASS", "postgres"),
    )


def create_database_if_missing() -> None:
    db_name = os.getenv("DB_NAME", "bank_reviews")
    conn = get_admin_connection("postgres")
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        if cur.fetchone():
            logger.info("Database '%s' already exists.", db_name)
        else:
            cur.execute(f'CREATE DATABASE "{db_name}"')
            logger.info("Created database '%s'.", db_name)
    conn.close()


def apply_schema() -> None:
    db_name = os.getenv("DB_NAME", "bank_reviews")
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_admin_connection(db_name)
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
    conn.close()
    logger.info("Applied schema from %s", SCHEMA_PATH)


def write_verification_report(verification: dict, inserted: int) -> None:
    lines = [
        "# PostgreSQL Verification Results\n",
        f"**Rows submitted for insert:** {inserted}\n",
        "## Reviews per bank\n",
        "| Bank | Review count |",
        "|------|--------------|",
    ]
    for bank_name, count in verification["count_per_bank"]:
        lines.append(f"| {bank_name} | {count} |")

    lines.extend(["\n## Average rating per bank\n", "| Bank | Avg rating |", "|------|------------|"])
    for bank_name, avg in verification["avg_rating_per_bank"]:
        lines.append(f"| {bank_name} | {avg} |")

    lines.append(f"\n## Null sentiment fields\n\n- Count: **{verification['null_check']}**\n")

    VERIFICATION_REPORT.parent.mkdir(parents=True, exist_ok=True)
    VERIFICATION_REPORT.write_text("\n".join(lines), encoding="utf-8")
    logger.info("Wrote %s", VERIFICATION_REPORT)


def main() -> None:
    if not ANALYZED_REVIEWS_PATH.exists():
        raise FileNotFoundError(
            f"Missing {ANALYZED_REVIEWS_PATH}. Run: python scripts/run_analysis.py"
        )

    create_database_if_missing()
    apply_schema()

    df = pd.read_csv(ANALYZED_REVIEWS_PATH)
    conn = get_admin_connection(os.getenv("DB_NAME", "bank_reviews"))
    try:
        inserted = insert_reviews(df, conn)
        verification = run_verification_queries(conn)
    finally:
        conn.close()

    write_verification_report(verification, inserted)
    print("\n=== Verification ===")
    for row in verification["count_per_bank"]:
        print(f"  {row[0]}: {row[1]} reviews")
    for row in verification["avg_rating_per_bank"]:
        print(f"  {row[0]}: avg rating {row[1]}")
    print(f"  Null sentiment fields: {verification['null_check']}")


if __name__ == "__main__":
    main()
