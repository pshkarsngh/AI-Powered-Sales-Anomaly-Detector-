"""Generate a realistic monthly sales dataset for SparkMart Superstore.

The data has a growth trend, seasonality, ONE real anomaly (festival sales spike)
and ONE data-entry error (an impossible outlier) so the anomaly detector can be
demonstrated on both cases.

For a real project, replace this with a public dataset:
    - Kaggle "supermarket sales": https://www.kaggle.com/datasets/aungpyaeap/supermarket-sales
    - Kaggle "retail sales": https://www.kaggle.com/datasets/rohitsahoo/sales-forecasting
    - Or any CSV you can export to Sheets
The pipeline (scripts/anomaly_detector.py) works with any monthly `date, sales` CSV.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)

MONTHS = pd.period_range("2023-01", "2024-12", freq="M")


def build_sales() -> pd.DataFrame:
    months = np.arange(len(MONTHS))

    # Base: ~55 L per month, growing ~1% per month, plus weekend/season noise.
    trend = 55.0 * (1.01 ** months)
    seasonality = 6.0 * np.sin(months / 12 * 2 * np.pi)  # peak around year-end
    noise = RNG.normal(0, 2.5, size=len(months))

    sales = trend + seasonality + noise

    df = pd.DataFrame(
        {
            "date": MONTHS.to_timestamp("M").normalize(),
            "sales_lakh": np.round(sales, 2),
        }
    )
    df["sales_lakh"] = df["sales_lakh"].clip(lower=0)
    return df


def inject_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Add one real spike and one data-entry error."""
    # REAL anomaly: Diwali mega-sale (Nov 2023) + Christmas rush (Dec 2023).
    df.loc[df["date"] == pd.Timestamp("2023-11-30"), "sales_lakh"] = 91.4
    df.loc[df["date"] == pd.Timestamp("2023-12-31"), "sales_lakh"] = 78.9

    # DATA-ENTRY ERROR: an extra digit typed (Aug 2024) — an impossible jump.
    # Someone typed 254.6 instead of 25.46 (or duplicated a digit from 65.4).
    df.loc[df["date"] == pd.Timestamp("2024-08-31"), "sales_lakh"] = 254.6

    # Keep one flat month that looks low (Apr 2023) to contrast with real dips.
    return df


def main() -> None:
    df = build_sales()
    df = inject_anomalies(df)
    out = "data/sales.csv"
    df.to_csv(out, index=False)
    print(f"Wrote {out} with {len(df)} rows:")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
