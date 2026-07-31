"""
Cross-Platform Ad Spend & ROI Analysis
Cleans the Kaggle 'Global Ads Performance (Google, Meta, TikTok)' CSV,
flags data-quality issues, derives KPIs, and fits a simple per-platform
spend->revenue model to estimate marginal return on ad spend.

Usage:
    python clean_and_analyze.py path/to/raw_ads_data.csv
"""

import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ---- 1. CONFIG: adjust to match the real CSV's column names -----------
COLUMN_MAP = {
    "date": "date",
    "platform": "platform",
    "campaign_id": "campaign_id",
    "campaign_name": "campaign_name",
    "objective": "objective",
    "country": "country",
    "device": "device",
    "age_group": "age_group",
    "impressions": "impressions",
    "clicks": "clicks",
    "spend": "spend",
    "conversions": "conversions",
    "revenue": "revenue",
}

NUMERIC_COLS = ["impressions", "clicks", "spend", "conversions", "revenue"]


def load_and_clean(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.rename(columns={v: k for k, v in COLUMN_MAP.items() if v in df.columns})
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    for col in NUMERIC_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def quality_report(df: pd.DataFrame) -> None:
    """Print, don't silently fix. This is the 'identify anomalies' deliverable."""
    print("=== DATA QUALITY REPORT ===")
    print(f"Rows: {len(df)}")

    nulls = df.isna().sum()
    nulls = nulls[nulls > 0]
    if len(nulls):
        print("\nNull counts by column:")
        print(nulls)

    dupes = df.duplicated(subset=["date", "campaign_id"]).sum()
    print(f"\nDuplicate (date, campaign_id) rows: {dupes}")

    impossible = df[(df["clicks"] > df["impressions"])]
    print(f"Rows where clicks > impressions (impossible): {len(impossible)}")

    ghost_conversions = df[(df["spend"] == 0) & (df["conversions"] > 0)]
    print(f"Rows with $0 spend but nonzero conversions: {len(ghost_conversions)}")

    # z-score outliers on CPA, within platform, to catch data-entry errors
    df["cpa_tmp"] = df["spend"] / df["conversions"].replace(0, np.nan)
    z = df.groupby("platform")["cpa_tmp"].transform(
        lambda x: (x - x.mean()) / x.std(ddof=0)
    )
    outliers = df[z.abs() > 3]
    print(f"CPA outliers (|z| > 3 within platform): {len(outliers)}")
    df.drop(columns=["cpa_tmp"], inplace=True)
    print("============================\n")


def add_kpis(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["ctr"] = df["clicks"] / df["impressions"]
    df["cpa"] = df["spend"] / df["conversions"].replace(0, np.nan)
    df["roas"] = df["revenue"] / df["spend"].replace(0, np.nan)
    return df


def fit_spend_revenue_model(df: pd.DataFrame) -> pd.DataFrame:
    """
    Simple OLS per platform: revenue = intercept + slope * spend.
    The slope is a plain-English 'marginal return on ad spend' number:
    for every extra $1 spent on this platform, how much extra revenue
    do we expect? This is the 'quantify business impact' number for the memo.
    """
    results = []
    for platform, g in df.groupby("platform"):
        g = g.dropna(subset=["spend", "revenue"])
        if len(g) < 10:
            continue
        x = g["spend"].values
        y = g["revenue"].values
        slope, intercept = np.polyfit(x, y, 1)
        r2 = np.corrcoef(x, y)[0, 1] ** 2
        results.append(
            {"platform": platform, "marginal_return_per_dollar": round(slope, 3),
             "intercept": round(intercept, 2), "r_squared": round(r2, 3), "n_campaigns": len(g)}
        )
    return pd.DataFrame(results).sort_values("marginal_return_per_dollar", ascending=False)


def make_charts(df: pd.DataFrame, outdir: str = ".") -> None:
    monthly = (
        df.assign(month=df["date"].dt.to_period("M").astype(str))
        .groupby(["month", "platform"], as_index=False)
        .agg(spend=("spend", "sum"), revenue=("revenue", "sum"))
    )
    monthly["roas"] = monthly["revenue"] / monthly["spend"]

    fig, ax = plt.subplots(figsize=(9, 5))
    for platform, g in monthly.groupby("platform"):
        ax.plot(g["month"], g["roas"], marker="o", label=platform)
    ax.set_title("ROAS by Platform Over Time")
    ax.set_ylabel("ROAS (revenue / spend)")
    ax.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    fig.savefig(f"{outdir}/roas_by_platform.png", dpi=150)


def main():
    if len(sys.argv) < 2:
        print("Usage: python clean_and_analyze.py path/to/raw_ads_data.csv")
        sys.exit(1)

    raw_path = sys.argv[1]
    df = load_and_clean(raw_path)
    quality_report(df)
    df = add_kpis(df)

    model_results = fit_spend_revenue_model(df)
    print("=== MARGINAL RETURN ON AD SPEND, BY PLATFORM ===")
    print(model_results.to_string(index=False))
    print("=================================================\n")

    df.to_csv("cleaned_ads_data.csv", index=False)
    model_results.to_csv("platform_marginal_returns.csv", index=False)
    make_charts(df)
    print("Wrote: cleaned_ads_data.csv, platform_marginal_returns.csv, roas_by_platform.png")


if __name__ == "__main__":
    main()
