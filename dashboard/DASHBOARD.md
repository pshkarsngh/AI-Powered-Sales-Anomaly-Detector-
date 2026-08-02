# Looker Studio Dashboard — Sales Anomaly Monitor

Looker Studio (free, https://lookerstudio.google.com) makes the anomaly work
visible to a non-technical audience. The dashboard is the "deliverable a manager
can open" — the Python analysis is what makes it defensible.

## 1. Upload the data

1. Open the scored output `outputs/sales_with_scores.csv` in Google Sheets
   (File → Import → Upload).
2. Add a calculated column so Looker can tell anomalies apart:
   - Column **flag**: `IF(is_data_error = "True", "Data error", IF(is_anomaly = "True", "Real spike", "Normal"))`
   - Column **impact_lakh**: `IF(flag = "Data error", 0, impact_lakh)`
3. Share the Sheet link (Anyone with the link → Viewer).

## 2. Create the dashboard

1. lookerstudio.google.com → **+ Blank report**.
2. **Add data** → Google Sheets → pick the sheet above.
3. Set the date range to the full dataset (or "auto").

## 3. Charts to build (5 tiles)

| # | Tile | How |
|---|------|-----|
| 1 | **KPI — Average monthly sales** | Scorecard, metric `AVG(sales)` |
| 2 | **KPI — Anomalies detected** | Scorecard, metric `COUNT()`, filter `flag != Normal` |
| 3 | **KPI — Impact of real spikes** | Scorecard, metric `SUM(impact_lakh)`, filter `flag = Real spike` |
| 4 | **Line chart — Sales vs Expected** | Dimension `date`, metrics `sales` + `expected` |
| 5 | **Bar chart — Sales by month, colored by flag** | Dimension `date`, metric `sales`, style → bar colors by dimension **flag** (real spike = red, data error = dark red, normal = blue) |

## 4. Make it interactive (optional but impressive)

- Add a **date range control** at the top.
- Add a **filter control on `flag`** so a viewer can isolate anomalies.
- Add a **scorecard for the worst month** (MAX(sales)) so the 254.6L error jumps out.

## 5. Publish + share

- Click **Share** → **Publish** to the web, and copy the public link into your
  README and resume. This mirrors the job posting's "conduct custom analysis to
  uncover insights" and gives recruiters a clickable artifact.

---

**Note:** the numbers in the dashboard must match the Python analysis. If they
ever diverge, trust the script (`anomaly_detector.py`) and fix the sheet — the
AI never runs the analysis, it only drafts the narrative.
