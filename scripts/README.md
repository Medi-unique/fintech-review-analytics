# Scripts

| Script | Description |
|--------|-------------|
| `run_scrape.py` | Scrape Play Store reviews and preprocess to `data/raw/clean_reviews.csv` |
| `run_analysis.py` | Run sentiment + thematic analysis |
| `run_db_insert.py` | Load analyzed reviews into PostgreSQL |
| `run_visualizations.py` | Generate insight plots |

Run from project root:

```bash
python scripts/run_scrape.py
python scripts/run_analysis.py
python scripts/run_db_insert.py
python scripts/run_visualizations.py
```
