"""Feed the anomaly summary to Gemini and auto-draft a one-page executive brief.

The analysis (scripts/anomaly_detector.py) is done by you in Python; this step
only uses the LLM to translate those computed numbers into a polished narrative.
Everything is human-verified — treat the LLM output as a draft, not the truth.

Usage:
    1. Get a free Gemini API key: https://aistudio.google.com/apikey
    2. Set it as an environment variable GEMINI_API_KEY
    3. Run:
         python scripts/gemini_brief.py                # real API call
         python scripts/gemini_brief.py --dry-run      # offline, template brief
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
SUMMARY_JSON = PROJECT_DIR / "outputs" / "anomaly_summary.json"
BRIEF_MD = PROJECT_DIR / "outputs" / "executive_brief.md"

MODEL = "gemini-2.5-flash"

PROMPT = """You are a senior data analyst writing an executive brief for the CFO.
Use ONLY the numbers provided below (all in Indian Rupees, "L" = lakh = Rs 100,000).
Write a concise one-page brief with these sections:
1. Headline summary (2-3 sentences)
2. What happened — the anomalous months and what they look like
3. Real anomaly vs data-error verdict for each flagged month, with reasoning
4. Business impact quantified in Rs
5. Recommended actions (3-4 bullets)

Be specific, honest, and do not invent numbers that are not in the input.

INPUT:
{json_data}
"""

TEMPLATE_BRIEF = """# Executive Brief — Monthly Sales Anomaly Report

**Company:** SparkMart Superstore · **Period:** {period}

## 1. Headline summary
Over the {n_months}-month period, sales anomalies were detected in **{n_anomalies}
months** — **{n_real_spikes} real spike** and **{n_data_errors} data-entry error**.
The real spike (festival season, {real_month}) added an estimated
**Rs.{total_impact_rs:,}** of incremental revenue. The data-entry error
({error_month}) was **not a genuine sales event** — it was a data-quality problem
that would have overstated monthly sales by an impossible margin if unreported.

## 2. What happened
- **{real_month}** — sales of Rs.{real_sales} L against a baseline of
  Rs.{real_expected} L. Flagged as a real spike (robust z = {real_z_mad}).
- **{error_month}** — sales of Rs.{error_sales} L against a baseline of
  Rs.{error_expected} L. Implausible magnitude (robust z = {error_z_mad}).

## 3. Real spike vs data-error verdict
| Month | Sales (Rs L) | Baseline (Rs L) | Robust z | Verdict |
|---|---|---|---|---|
| {real_month} | {real_sales} | {real_expected} | {real_z_mad} | REAL SPIKE |
| {error_month} | {error_sales} | {error_expected} | {error_z_mad} | DATA-ENTRY ERROR |

The {real_month} spike is consistent with the Diwali/festival season and is
confirmed as genuine. The {error_month} value exceeds any plausible capacity and
fails every sanity check (negative-to-absurd magnitude, >3x trailing median) —
classified as a data-entry error.

## 4. Business impact
- Real spike incremental revenue: **Rs.{real_impact_rs:,}**
- Data error would have overstated the month by an apparent Rs.{error_impact_rs:,};
  it is excluded from any forecast or growth read.
- Total verified impact from real anomalies: **Rs.{total_impact_rs:,}**

## 5. Recommended actions
1. Keep the {real_month} spike in the numbers (genuine demand) and factor it into
   next year's festival planning/stocking.
2. Add validation rules to block negative or >3x-trailing-median values at entry.
3. Investigate the {error_month} entry source (export/upload path, POS import) to
   prevent recurrence.
4. Re-run the anomaly scan monthly with a robust z-score so genuine spikes are not
   masked by bad data.
"""


def build_summary_dict() -> dict:
    return json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))


def dry_run_brief(s: dict) -> str:
    by_month = {a["month"][:10]: a for a in s["anomalies"]}
    real = next((a for a in s["anomalies"] if a["classification"] == "REAL SPIKE"), {})
    err = next(
        (a for a in s["anomalies"] if a["classification"] == "DATA-ENTRY ERROR"), {}
    )

    def g(a, k, default="n/a"):
        return a.get(k, default)

    return TEMPLATE_BRIEF.format(
        period=s["period"],
        n_months=s["n_months"],
        n_anomalies=s["n_anomalies"],
        n_real_spikes=s["n_real_spikes"],
        n_data_errors=s["n_data_errors"],
        real_month=g(real, "month")[:10],
        error_month=g(err, "month")[:10],
        real_sales=g(real, "sales_lakh"),
        error_sales=g(err, "sales_lakh"),
        real_expected=g(real, "expected_lakh"),
        error_expected=g(err, "expected_lakh"),
        real_z_mad=g(real, "z_mad"),
        error_z_mad=g(err, "z_mad"),
        real_impact_rs=round(g(real, "impact_rs", 0)),
        error_impact_rs=round(g(err, "impact_rs", 0)),
        total_impact_rs=round(s["total_impact_lakh"] * 100_000),
    )


def api_brief(s: dict) -> str:
    from google import genai

    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit(
            "GEMINI_API_KEY not set. Get a free key at https://aistudio.google.com/apikey\n"
            "or run with --dry-run to generate an offline template brief."
        )
    client = genai.Client(api_key=key)
    resp = client.models.generate_content(
        model=MODEL,
        contents=PROMPT.format(json_data=json.dumps(s, indent=2)),
    )
    return resp.text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="generate template brief without calling the API")
    args = parser.parse_args()

    summary = build_summary_dict()
    brief = dry_run_brief(summary) if args.dry_run else api_brief(summary)

    BRIEF_MD.write_text(brief, encoding="utf-8")
    tag = "DRY-RUN template" if args.dry_run else f"Gemini ({MODEL})"
    print(f"Wrote {tag} executive brief to {BRIEF_MD}")


if __name__ == "__main__":
    main()
