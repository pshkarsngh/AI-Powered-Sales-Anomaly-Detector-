# Executive Brief — Monthly Sales Anomaly Report

**Company:** SparkMart Superstore · **Period:** 2023-01-31 to 2024-12-31

## 1. Headline summary
Over the 24-month period, sales anomalies were detected in **2
months** — **1 real spike** and **1 data-entry error**.
The real spike (festival season, 2023-11-30) added an estimated
**Rs.3,551,000** of incremental revenue. The data-entry error
(2024-08-31) was **not a genuine sales event** — it was a data-quality problem
that would have overstated monthly sales by an impossible margin if unreported.

## 2. What happened
- **2023-11-30** — sales of Rs.91.4 L against a baseline of
  Rs.55.89 L. Flagged as a real spike (robust z = 3.38).
- **2024-08-31** — sales of Rs.254.6 L against a baseline of
  Rs.68.34 L. Implausible magnitude (robust z = 23.6).

## 3. Real spike vs data-error verdict
| Month | Sales (Rs L) | Baseline (Rs L) | Robust z | Verdict |
|---|---|---|---|---|
| 2023-11-30 | 91.4 | 55.89 | 3.38 | REAL SPIKE |
| 2024-08-31 | 254.6 | 68.34 | 23.6 | DATA-ENTRY ERROR |

The 2023-11-30 spike is consistent with the Diwali/festival season and is
confirmed as genuine. The 2024-08-31 value exceeds any plausible capacity and
fails every sanity check (negative-to-absurd magnitude, >3x trailing median) —
classified as a data-entry error.

## 4. Business impact
- Real spike incremental revenue: **Rs.3,551,333**
- Data error would have overstated the month by an apparent Rs.18,626,000;
  it is excluded from any forecast or growth read.
- Total verified impact from real anomalies: **Rs.3,551,000**

## 5. Recommended actions
1. Keep the 2023-11-30 spike in the numbers (genuine demand) and factor it into
   next year's festival planning/stocking.
2. Add validation rules to block negative or >3x-trailing-median values at entry.
3. Investigate the 2024-08-31 entry source (export/upload path, POS import) to
   prevent recurrence.
4. Re-run the anomaly scan monthly with a robust z-score so genuine spikes are not
   masked by bad data.
