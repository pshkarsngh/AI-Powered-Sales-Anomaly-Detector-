"""AI-Powered Sales Anomaly Detector — Project 1.

Pipeline:
    1. Load monthly sales CSV.
    2. Compute mean, std-dev and z-score for each month.
    3. Flag months with |z| > 2 as anomalies (both a global z-score and a
       rolling 6-month baseline z-score to stay robust to trend).
    4. Classify each anomaly as a REAL SPIKE vs a DATA-ENTRY ERROR
       (negative values, impossible magnitudes, extreme z).
    5. Quantify the business impact (deviation from expected) in Rs.
    6. Export: scored CSV, machine-readable JSON summary (for the LLM step),
       and a chart with anomalies highlighted + trend line.

Run:
    python scripts/anomaly_detector.py [--csv path/to/sales.csv] [--z 2.0]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

matplotlib.use("Agg")

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "outputs"

DEFAULT_CSV = DATA_DIR / "sales.csv"
ANOMALY_Z = 2.0
HARD_ERROR_Z = 5.0  # |z| above this is almost certainly a data-entry error
ERROR_MULT = 3.0  # value > 3x trailing 3-month median => suspicious


def detect_anomalies(df: pd.DataFrame, z_thresh: float) -> pd.DataFrame:
    sales = df["sales"].astype(float)

    df["mean_global"] = sales.mean()
    df["std_global"] = sales.std(ddof=1)
    df["z_global"] = (sales - df["mean_global"]) / df["std_global"]

    # Robust z-score (median + MAD). One extreme outlier inflates the ordinary
    # std-dev and can hide real spikes, so this cross-check is essential.
    df["median_global"] = sales.median()
    mad = np.median(np.abs(sales - sales.median()))
    df["mad_global"] = 1.4826 * mad
    df["z_mad"] = (sales - df["median_global"]) / df["mad_global"]

    df["mean_roll"] = sales.rolling(6, min_periods=3).mean().shift(1)
    df["std_roll"] = sales.rolling(6, min_periods=3).std(ddof=1).shift(1)
    df["z_roll"] = (sales - df["mean_roll"]) / df["std_roll"]

    df["expected"] = df["mean_roll"].fillna(df["median_global"])

    df["is_anomaly"] = (
        df["z_global"].abs() > z_thresh
    ) | (df["z_roll"].abs() > z_thresh) | (df["z_mad"].abs() > 2.5)

    df["is_data_error"] = False
    df.loc[df["sales"] < 0, "is_data_error"] = True
    df.loc[df["z_global"].abs() > HARD_ERROR_Z, "is_data_error"] = True
    df.loc[df["z_mad"].abs() > HARD_ERROR_Z, "is_data_error"] = True
    suspicious = df["sales"] > ERROR_MULT * df["sales"].rolling(3).median().shift(1)
    df.loc[suspicious.fillna(False), "is_data_error"] = True

    df["impact_lakh"] = np.where(
        df["is_anomaly"], df["sales"] - df["expected"], np.nan
    )
    df["impact_rs"] = df["impact_lakh"] * 100_000
    return df


def build_summary(df: pd.DataFrame, z_thresh: float) -> dict:
    anoms = df[df["is_anomaly"]]
    real = anoms[~anoms["is_data_error"]]
    errors = anoms[anoms["is_data_error"]]

    records = []
    for _, r in anoms.iterrows():
        records.append(
            {
                "month": str(r["date"]),
                "sales_lakh": round(r["sales"], 2),
                "z_global": round(r["z_global"], 2),
                "z_mad": round(r["z_mad"], 2),
                "z_roll": (
                    round(r["z_roll"], 2) if pd.notna(r["z_roll"]) else None
                ),
                "expected_lakh": round(r["expected"], 2),
                "impact_lakh": round(r["impact_lakh"], 2),
                "impact_rs": round(r["impact_rs"], 0),
                "classification": (
                    "DATA-ENTRY ERROR" if r["is_data_error"] else "REAL SPIKE"
                ),
            }
        )

    return {
        "dataset": "SparkMart Superstore monthly sales",
        "period": f"{df['date'].min().date()} to {df['date'].max().date()}",
        "n_months": int(len(df)),
        "overall_mean_lakh": round(df["sales"].mean(), 2),
        "overall_std_lakh": round(df["sales"].std(ddof=1), 2),
        "robust_median_lakh": round(df["sales"].median(), 2),
        "robust_mad_lakh": round(df["mad_global"].iloc[0], 2),
        "z_threshold": z_thresh,
        "n_anomalies": int(anoms["date"].count()),
        "n_real_spikes": int(real["date"].count()),
        "n_data_errors": int(errors["date"].count()),
        "total_impact_lakh": round(
            float(real["impact_lakh"].sum()) if not real.empty else 0.0, 2
        ),
        "anomalies": records,
    }


def plot_chart(df: pd.DataFrame, out_png: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.plot(
        df["date"],
        df["sales"],
        marker="o",
        color="#2b6cb0",
        linewidth=1.6,
        label="Monthly sales (₹ lakh)",
    )
    ax.plot(
        df["date"],
        df["expected"],
        color="#718096",
        linestyle="--",
        linewidth=1.2,
        label="Expected (6-mo baseline)",
    )

    err = df[df["is_data_error"]]
    real = df[df["is_anomaly"] & ~df["is_data_error"]]
    if not real.empty:
        ax.scatter(
            real["date"], real["sales"], color="#e53e3e", s=90, zorder=5,
            label="Real spike",
        )
    if not err.empty:
        ax.scatter(
            err["date"], err["sales"], marker="X", color="#9b2c2c", s=120,
            zorder=5, label="Data-entry error",
        )

    for _, r in pd.concat([err, real]).iterrows():
        label = "ERROR" if r["is_data_error"] else f"z={r['z_global']:.1f}"
        ax.annotate(
            label,
            (r["date"], r["sales"]),
            textcoords="offset points",
            xytext=(0, 10),
            ha="center",
            fontsize=9,
            fontweight="bold",
            color="#9b2c2c" if r["is_data_error"] else "#e53e3e",
        )

    ax.set_title("SparkMart Superstore — Monthly Sales with Anomalies Highlighted")
    ax.set_ylabel("Sales (₹ lakh)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument("--z", type=float, default=ANOMALY_Z)
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    df.columns = [c.strip().lower() for c in df.columns]
    date_col = next((c for c in df.columns if c in ("date", "month")), df.columns[0])
    sales_col = next(
        (c for c in df.columns if "sales" in c or "revenue" in c), df.columns[1]
    )
    df = df[[date_col, sales_col]].rename(
        columns={date_col: "date", sales_col: "sales"}
    )
    df["date"] = pd.to_datetime(df["date"]).dt.to_period("M").dt.to_timestamp("M")

    df = detect_anomalies(df, args.z)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary = build_summary(df, args.z)

    scored_csv = OUTPUT_DIR / "sales_with_scores.csv"
    df.to_csv(scored_csv, index=False)

    json_out = OUTPUT_DIR / "anomaly_summary.json"
    json_out.write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8"
    )

    png_out = OUTPUT_DIR / "sales_anomalies.png"
    plot_chart(df, png_out)

    print(f"Loaded {len(df)} months from {args.csv}")
    print(f"Overall mean: Rs.{summary['overall_mean_lakh']:.2f} L | "
          f"std: Rs.{summary['overall_std_lakh']:.2f} L | z-threshold: {args.z}")
    print(f"Anomalies found: {summary['n_anomalies']} "
          f"({summary['n_real_spikes']} real, {summary['n_data_errors']} data errors)")
    print(f"Total impact of real spikes: Rs.{summary['total_impact_lakh']:.2f} L "
          f"= Rs.{summary['total_impact_lakh'] * 100000:,.0f}")
    for r in summary["anomalies"]:
        print(f"  {r['month']}: {r['sales_lakh']} L "
              f"(z={r['z_global']}) -> {r['classification']}, "
              f"impact Rs.{r['impact_rs']:,.0f}")
    print(f"\nWrote: {scored_csv}\n       {json_out}\n       {png_out}")


if __name__ == "__main__":
    main()
