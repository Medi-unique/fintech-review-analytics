#!/usr/bin/env python3
"""CLI: insert analyzed reviews into PostgreSQL."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db_insert import load_and_insert


def main() -> None:
    result = load_and_insert()
    print("Inserted rows:", result["inserted"])
    print("Verification:", result["verification"])


if __name__ == "__main__":
    main()
