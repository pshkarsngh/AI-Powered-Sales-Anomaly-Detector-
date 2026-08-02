# Project 1 — AI-Powered Sales Anomaly Detector

Detect anomalous months in retail sales, verify whether each one is a **real
spike** or a **data-entry error**, quantify the business impact, and use an LLM
(Gemini) to auto-draft the executive brief. **AI-assisted, human-verified**: all
statistics are computed in Python; the LLM only translates the numbers into prose.

> Job-posting tie-in: *"Assess data accurately and identify anomalies... conduct
> custom analysis to uncover insights."*

---

## Problem

SparkMart Superstore needs a monthly early-warning system for sales. Not every
jump in sales is good news: a spike could be a genuine demand surge (festival
season) or a typo in the books that, if unreported, corrupts forecasts, KPIs and
tax filings. The goal: flag anomalies, tell the two apart, and put a rupee figure
on the impact — in time for the finance team to act.

## Approach

1. **Data** — monthly sales CSV (`data/sales.csv`, Jan 2023 – Dec 2024). The repo
   ships a generated sample with known anomalies for reproducibility; swap in any
   real dataset (Kaggle *supermarket sales*, *retail sales*, etc.) — the script
   auto-detects the date/sales columns.
2. **Statistics (Python, no AI)** — `scripts/anomaly_detector.py`:
   - Global **z-score** vs mean/std.
   - **Robust z-score** (median + MAD) — the ordinary std-dev is inflated by one
     extreme outlier and can *hide* a real spike, so this cross-check matters.
   - **Rolling 6-month baseline** z-score to stay robust to trend.
   - Flags any month with `|z| > 2`.
3. **Verdict** — each flag is classified:
   - `DATA-ENTRY ERROR`: negative values, `|z| > 5`, or `>3x` the trailing
     3-month median (a "typed an extra digit" signature).
   - `REAL SPIKE`: genuine, explainable by season/events.
4. **Impact** — deviation from baseline, in ₹ lakh.
5. **LLM brief** — `scripts/gemini_brief.py` feeds `outputs/anomaly_summary.json`
   to Gemini 2.5 Flash and drafts a one-page executive brief (run with `--dry-run`
   for an offline template). Every number is human-verified before release.
6. **Dashboard** — Looker Studio build guide in `dashboard/DASHBOARD.md`.

## Results

| Month | Sales (₹ L) | Baseline (₹ L) | Robust z | Verdict | Impact |
|---|---|---|---|---|---|
| 2023-11 | 91.4 | 55.89 | 3.38 | REAL SPIKE | +₹35.5 L (₹3.55 M) |
| 2024-08 | 254.6 | 68.34 | 23.6 | DATA-ENTRY ERROR | n/a (₹18.6 M if faked) |

- **1 real spike** (Nov 2023, Diwali/festival): incremental revenue ≈
  **₹35.5 lakh**. The simple global z-score missed it (masked by the outlier's
  inflated std) — the robust/MAD z-score caught it.
- **1 data-entry error** (Aug 2024, 254.6L is an implausible `>3x` median jump):
  a genuine value of ~₹65 L was expected. Without detection this would have been
  reported as ₹18.6 L *more* than real sales.

Full outputs: `outputs/anomaly_summary.json`, `outputs/sales_with_scores.csv`,
`outputs/sales_anomalies.png`, `outputs/executive_brief.md`.

## Recommendations

1. Keep the Nov 2023 spike (real demand) and bake it into next year's festival
   planning/stocking.
2. Add entry-time validation: reject negatives and `>3x` trailing-median values.
3. Trace how the Aug 2024 value got in (POS import/export path) to stop the source.
4. Re-run this scan monthly — the script is the audit trail; the dashboard is the
   communication layer.

## Interview talking point

> "I found an anomaly, verified whether it was real or a data error, and
> quantified the impact at ₹35.5 lakh for the real spike. The apparent ₹18.6
> lakh data error was excluded from any forecast."

## Run it yourself

```bash
pip install -r requirements.txt
python scripts/generate_sample_data.py   # rebuild sample data
python scripts/anomaly_detector.py       # full analysis -> outputs/
python scripts/gemini_brief.py --dry-run # offline brief
# or with a real key:
set GEMINI_API_KEY=your_key
python scripts/gemini_brief.py
```

## Files

```
project-01-sales-anomaly-detector/
├── data/sales.csv              # monthly sales (sample, reproducible)
├── scripts/
│   ├── generate_sample_data.py # builds the sample with 1 spike + 1 error
│   ├── anomaly_detector.py     # stats, z-scores, verdict, impact, chart
│   └── gemini_brief.py         # LLM executive brief (API or --dry-run)
├── outputs/
│   ├── sales_with_scores.csv   # every month scored + flagged
│   ├── anomaly_summary.json    # machine-readable numbers for the LLM
│   ├── sales_anomalies.png     # chart: sales, baseline, anomalies
│   └── executive_brief.md      # one-page brief (draft to verify)
└── dashboard/DASHBOARD.md      # Looker Studio build guide
```
