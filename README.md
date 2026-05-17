# Fintech Review Analytics

End-to-end pipeline that scrapes Google Play Store reviews for three Ethiopian banks (CBE, BOA, Dashen), performs sentiment and thematic NLP analysis, stores results in PostgreSQL, and generates stakeholder visualizations.

## Project structure

```
fintech-review-analytics/
├── data/raw/              # CSV outputs (git-ignored)
├── notebooks/             # Jupyter notebooks per task
├── src/                   # Core pipeline modules
├── scripts/               # CLI entry points
├── tests/                 # pytest unit tests
└── reports/               # Figures and reports
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # Configure PostgreSQL credentials
```

### PostgreSQL

**Option A — Docker (recommended):**

```bash
docker compose up -d
cp .env.example .env   # defaults: postgres/postgres
python scripts/setup_database.py
```

**Option B — Local PostgreSQL:**

```bash
createdb bank_reviews
psql -U postgres -d bank_reviews -f src/schema_setup.sql
cp .env.example .env   # set your credentials
python scripts/run_db_insert.py
```

Verification results are written to `reports/db_verification.md`.

## Task 1: Data collection & preprocessing

### Scraping methodology

- **Library:** [google-play-scraper](https://github.com/JoMingyu/google-play-scraper)
- **Apps:** CBE (`com.combanketh.mobilebanking`), BOA (`com.boa.boaMobileBanking`), Dashen (`com.dashen.dashensuperapp`)
- **Locale:** `lang=en`, `country=et`
- **Sort:** Newest first, paginated in batches of 200
- **Target:** 400+ reviews per bank (1,200+ total)
- **Retries:** Exponential backoff (up to 5 attempts) on transient errors

### Preprocessing

- Drop duplicates on `(review, date, bank)`
- Drop rows missing review text or rating
- Normalize dates to `YYYY-MM-DD`
- Validate ratings in range 1–5
- Output: `data/raw/clean_reviews.csv` with columns `review_id, review, rating, date, bank, source`

```bash
python scripts/run_scrape.py
```

## Task 2: Sentiment & thematic analysis

- **Sentiment:** `distilbert-base-uncased-finetuned-sst-2-english` via Hugging Face `pipeline`
- **Neutral rule:** Borderline confidence (0.55–0.65) when label contradicts star rating
- **Themes:** TF-IDF keyword extraction + rule-based mapping to 5 business themes

```bash
python scripts/run_analysis.py
```

Output: `data/raw/analyzed_reviews.csv`

## Task 3: PostgreSQL

Schema: `banks` and `reviews` tables in `src/schema_setup.sql`.

```bash
python scripts/run_db_insert.py
```

Verification queries are run automatically (count per bank, average rating, null checks).

## Task 4: Insights & visualizations

```bash
python scripts/run_visualizations.py
```

Plots saved under `reports/figures/`.

## Testing & CI

```bash
pytest tests/ -v
```

GitHub Actions runs tests on every push to `main` (see `.github/workflows/unittests.yml`).

## Branch workflow

| Branch | Task | Status |
|--------|------|--------|
| `task-1` | Scraping + preprocessing | Merged to `main` |
| `task-2` | Sentiment + themes | Merged to `main` |
| `task-3` | PostgreSQL | Merged to `main` |
| `task-4` | Visualizations + report | Merged to `main` |

**Repository:** https://github.com/Medi-unique/fintech-review-analytics

### Generate reports

```bash
python scripts/run_visualizations.py
python scripts/generate_pdf_report.py   # -> reports/final_report.pdf
```

### Database verification (Task 3)

After `python scripts/setup_database.py`, see `reports/db_verification.md`:

- **1,173** reviews loaded across 3 banks
- **0** null sentiment fields
- Avg ratings: CBE 4.13 | BOA 3.66 | Dashen 3.97

## Ethics & limitations

- **Negativity bias:** Dissatisfied users review more often than satisfied ones.
- **Sampling bias:** Date-limited scraping may miss older cohorts.
- **Language:** English-only reviews; Amharic feedback may be underrepresented.
- **Rate limits:** Play Store may cap pagination; document and extend date range if needed.

## Team

Omega Consultancy — Customer Experience Analytics for Fintech Apps (Week 2).
