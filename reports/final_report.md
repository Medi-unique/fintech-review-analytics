# Customer Experience Analytics for Fintech Apps

**Omega Consultancy | Final Report | May 2026**

---

## Executive Summary

Omega Consultancy analyzed **1,173 Google Play Store reviews** across three Ethiopian mobile banking apps: Commercial Bank of Ethiopia (CBE), Bank of Abyssinia (BOA), and Dashen Bank. Using a reproducible pipeline (scrape, clean, DistilBERT sentiment, TF-IDF themes, PostgreSQL storage, and stakeholder visualizations), we found:

- **BOA** carries the highest negative sentiment burden (45.6%) and lowest average rating (3.66).
- **Slow transfers and loading delays** appear across all three banks, supporting a systemic performance investigation (Scenario 1).
- **Dashen** leads on feature-request themes; **CBE** leads on UI praise among satisfied users.

This report equips product managers with evidence-backed priorities for retention, feature investment, and support automation.

---

## 1. Approach

```text
Google Play -> Scrape -> Preprocess -> NLP Analysis -> PostgreSQL -> Visualizations -> Recommendations
```

| Stage | Tooling |
|-------|---------|
| Scraping | google-play-scraper |
| Sentiment | distilbert-base-uncased-finetuned-sst-2-english |
| Themes | TF-IDF + rule-based business themes |
| Database | PostgreSQL (banks + reviews tables) |
| Viz | Matplotlib, Seaborn |

---

## 2. Data Collection & Quality

### Methodology

- **Locale:** English, Ethiopia (`lang=en`, `country=et`)
- **Sort:** Newest reviews first, paginated (200 per request)
- **Target:** 400+ reviews per bank
- **Fields:** review text, rating (1-5), date, bank name, source

### Quality metrics

| Metric | Value |
|--------|-------|
| Raw scraped | 1,200 |
| Clean dataset | 1,173 |
| Duplicates removed | 27 |
| Missing critical fields | 0% |
| CBE / BOA / Dashen | 378 / 397 / 398 |

---

## 3. Sentiment Analysis

**Model choice:** DistilBERT SST-2 fine-tuned model. Selected over VADER/TextBlob for stronger performance on informal, short review text and contextual negation. Neutral labels applied when confidence is borderline (0.55-0.65) and contradicts star rating.

### Results by bank

| Bank | Positive | Negative | Neutral | Avg rating |
|------|----------|----------|---------|------------|
| CBE | 67.7% | 31.7% | 0.5% | 4.13 |
| BOA | 53.9% | 45.6% | 0.5% | 3.66 |
| Dashen | 65.3% | 34.4% | 0.3% | 3.97 |

**Finding:** Sentiment aligns with public Play Store ratings (CBE ~4.2, BOA ~3.4, Dashen ~4.1). BOA requires urgent attention on core reliability before feature expansion. See Figure 1 in Section 6 for the sentiment distribution chart.

### Sentiment vs star rating

Mean model confidence remains high across all star levels; 1-star reviews overwhelmingly map to negative sentiment, validating label quality.

---

## 4. Thematic Analysis

Five business themes: Account Access, Transaction Performance, UI & Design, Customer Support, Feature Requests.

| Theme | CBE | BOA | Dashen |
|-------|-----|-----|--------|
| Transaction Performance | 26 | 21 | 31 |
| UI & Design | 33 | 22 | 45 |
| Account Access | 6 | 12 | 11 |
| Customer Support | 17 | 14 | 10 |
| Feature Requests | 7 | 13 | 21 |

### Scenario 1 - Retaining users (slow transfers)

Transaction Performance themes and slow/loading/pending keywords appear in **all three banks**. This is a **systemic investigation area**, not a single-app anomaly. Recommend shared benchmarking of transfer API latency and in-app progress feedback.

### Scenario 2 - Enhancing features

Dashen shows the highest Feature Requests volume. Keywords: fingerprint, budgeting, faster transfers. CBE users praise UI; BOA users request stability before new features.

### Scenario 3 - Managing complaints

OTP, login, and transfer failures cluster under Account Access and Transaction Performance. These clusters should train support prioritization and an AI chatbot intent model.

---

## 5. Database Design

**Database:** `bank_reviews` (PostgreSQL)

**Tables:**
- `banks(bank_id, bank_name, app_name)`
- `reviews(review_id, bank_id, review_text, rating, review_date, sentiment_label, sentiment_score, identified_theme, source)`

Data loaded via `scripts/setup_database.py` with verification queries documented in `reports/db_verification.md`.

---

## 6. Visualizations

The following figures are generated from the analyzed review dataset (`analyzed_reviews.csv`).

### Figure 1 — Sentiment distribution by bank

Stacked bar chart showing the share of positive, neutral, and negative sentiment for each bank.

![Figure 1: Sentiment distribution by bank](figures/sentiment_distribution_by_bank.png)

### Figure 2 — Rating distribution per bank

Box plot comparing star-rating spread and outliers across CBE, BOA, and Dashen.

![Figure 2: Rating distribution per bank](figures/rating_distribution_per_bank.png)

### Figure 3 — Top keywords per bank

TF-IDF highlights the terms that most distinguish each bank's review corpus.

![Figure 3: Top keywords per bank](figures/top_keywords_per_bank.png)

### Figure 4 — Sentiment trend over time

Monthly mean sentiment score tracks whether user perception is improving or declining.

![Figure 4: Sentiment trend over time](figures/sentiment_trend_over_time.png)

### Figure 5 — Theme frequency by bank

Grouped bar chart of business-theme counts (Account Access, Transaction Performance, UI & Design, etc.).

![Figure 5: Theme frequency by bank](figures/theme_frequency_by_bank.png)

---

## 7. Bank-Specific Recommendations

### Commercial Bank of Ethiopia (CBE)

**Satisfaction drivers**
- Strong UI and Design sentiment among promoters; top keywords include good, app, nice.
- 76.7% of reviews are 4-5 stars.

**Pain points**
- Transaction Performance complaints (26 tagged reviews).
- Login/OTP friction in negative reviews.

**Actions**
1. Transfer performance initiative with real-time progress indicators.
2. Expand biometric login and multi-channel OTP fallback.

### Bank of Abyssinia (BOA)

**Satisfaction drivers**
- Users praise simplicity when transfers succeed.
- 66.2% high-star reviews indicate retained satisfied core.

**Pain points**
- Highest negative sentiment (45.6%) among the three banks.
- Account Access and OTP issues disproportionately cited.

**Actions**
1. Stability sprint: login, OTP, core transfers before new features.
2. Public status page and in-app incident messaging.

### Dashen Bank

**Satisfaction drivers**
- Leading UI & Design theme count (45 reviews).
- Feature-forward user base (21 Feature Request tagged reviews).

**Pain points**
- Transaction Performance highest among peers (31 reviews).
- Loading delays during peak usage.

**Actions**
1. Roadmap budgeting and financial wellness tools in Super App.
2. Peak-hour load testing with p95 latency SLO alerts.

---

## 8. Ethics & Limitations

- **Negativity bias:** Dissatisfied customers review more than silent satisfied users.
- **Sampling bias:** Newest-review pagination may under-represent older cohorts.
- **Language:** English-only NLP may undercount Amharic feedback.
- **Platform bias:** Play Store reviews skew Android users.

---

## 9. Suggested Next Steps

1. Pair review analytics with in-app NPS and crash telemetry.
2. A/B test transfer UX improvements with measured latency KPIs.
3. Deploy support chatbot trained on top complaint clusters (OTP, login, transfers).
4. Refresh dataset quarterly for trend monitoring.

---

*Omega Consultancy - Week 2 Customer Experience Analytics for Fintech Apps*
