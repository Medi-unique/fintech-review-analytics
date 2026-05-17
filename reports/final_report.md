# Final Report: Customer Experience Analytics for Fintech Apps

**Omega Consultancy | Final Submission**

---

## Executive Summary

We built an end-to-end pipeline analyzing **1,173 Google Play reviews** across CBE, BOA, and Dashen Bank. DistilBERT sentiment classification and TF-IDF thematic analysis reveal that **BOA faces the highest negative sentiment burden**, while **transaction performance** and **account access** themes appear across all three apps. This report provides evidence-backed recommendations for product and support teams.

---

## 1. Data Collection & Quality

- **Source:** Google Play Store (`google-play-scraper`)
- **Volume:** 1,200 scraped → 1,173 clean (<5% loss, 0% missing critical fields)
- **Per bank:** CBE 378 | BOA 397 | Dashen 398
- **Fields:** `review_id, review, rating, date, bank, source`

See [README.md](../README.md) for scraping methodology.

---

## 2. Sentiment Analysis

**Model:** `distilbert-base-uncased-finetuned-sst-2-english`

| Bank | % Positive | % Negative | Avg Rating |
|------|------------|------------|------------|
| CBE | 67.7% | 31.7% | 4.13 |
| BOA | 53.9% | 45.6% | 3.66 |
| Dashen | 65.3% | 34.4% | 3.97 |

**1-star reviews** show high model confidence (mean score 0.98) — strong alignment between low ratings and negative language.

---

## 3. Thematic Analysis

| Theme | CBE | BOA | Dashen |
|-------|-----|-----|--------|
| Transaction Performance | 26 | 21 | 31 |
| UI & Design | 33 | 22 | 45 |
| Account Access | 6 | 12 | 11 |
| Customer Support | 17 | 14 | 10 |
| Feature Requests | 7 | 13 | 21 |

**Scenario 2 — Feature requests:** Dashen leads in Feature Requests theme count; fingerprint/login keywords appear in Account Access reviews.

**Scenario 3 — Complaints:** OTP/login and transfer delays cluster under Account Access and Transaction Performance — priority areas for support automation.

---

## 4. Database Design

PostgreSQL database `bank_reviews` with normalized `banks` and `reviews` tables. Schema: [`src/schema_setup.sql`](../src/schema_setup.sql). Insertion via `scripts/run_db_insert.py`.

---

## 5. Bank-Specific Recommendations

### CBE
- **Drivers:** High positive sentiment; strong UI & Design mentions
- **Pain points:** Transaction delays; account access friction
- **Actions:** Optimize transfer flow; expand fingerprint login rollout

### BOA
- **Drivers:** Positive reviews cite ease of use when app works
- **Pain points:** Highest negative sentiment share; support responsiveness
- **Actions:** Stability sprint on core transfers; dedicated OTP delivery monitoring

### Dashen
- **Drivers:** Feature-forward user base; strong UI sentiment
- **Pain points:** Transaction performance complaints
- **Actions:** Ship budgeting tools roadmap; performance testing on peak hours

---

## 6. Ethics & Limitations

- Negativity bias in voluntary reviews
- English-only NLP may miss Amharic feedback
- Scraping limited to publicly visible reviews

---

## 7. Suggested Next Steps

1. Integrate in-app feedback to complement Play Store bias
2. A/B test transfer flow improvements with latency metrics
3. Deploy support chatbot trained on top complaint clusters (OTP, login, transfers)

---

*Export this document to PDF for submission. Visualizations: `reports/figures/`.*
