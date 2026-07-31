# Cross-Platform Ad Spend & ROI Analysis (Google vs. Meta vs. TikTok)

A portfolio project built specifically for the **Google Data Analytics Apprenticeship**
(March 2027 start). It's scoped to be finishable in 1–2 weeks of evening work, and every
piece maps directly to a line in the job's "Responsibilities" section.

## Dataset

**Kaggle: [Global Ads Performance (Google, Meta, TikTok)](https://www.kaggle.com/datasets/nudratabbas/global-ads-performance-google-meta-tiktok)**

Campaign-level advertising performance data across Google Ads, Meta Ads, and TikTok Ads —
impressions, clicks, spend, conversions, and revenue, with realistic relationships between
them. This is the closest public analogue to what the job description literally asks for:
> "Use data to quantify the business impact of Google media recommendations."

Here the "recommendation" you're quantifying is a budget-allocation recommendation across
platforms/campaigns — same shape of problem, public data.

**Before you start:** download the CSV, open it, and confirm the real column names — Kaggle's
page is JS-rendered so I couldn't scrape the exact schema. The scripts below assume:

```
date, platform, campaign_id, campaign_name, objective, country, device,
age_group, impressions, clicks, spend, conversions, revenue
```

Rename columns in `python/clean_and_analyze.py` (top of file, `COLUMN_MAP`) to match
whatever the actual CSV has — the rest of the pipeline doesn't care.

## Why this project, mapped to the job posting

| Job responsibility | What you build |
|---|---|
| "Assess data accurately and identify anomalies" | Python data-quality checks: nulls, duplicate campaign rows, negative/zero spend with nonzero conversions, CTR/CPA outliers via z-score |
| "Create documents for knowledge sharing" | A one-page written memo (Markdown or Doc) summarizing findings for a non-technical stakeholder — no jargon, just "what should we do" |
| "Conduct custom analysis to uncover industry insights" | SQL: platform/region/device breakdowns, month-over-month trends, best/worst campaigns by ROAS |
| "Use data to quantify the business impact of media recommendations" | Python: a simple regression/elasticity model estimating incremental revenue per additional ₹/$ of spend, by platform — this is your "if we shift budget from X to Y, here's the expected impact" number |
| "Understand the data lifecycle" | You touch every stage: raw CSV → cleaned table (Python) → queried/aggregated (SQL) → modeled (Python) → presented (Excel dashboard) |
| "Use spreadsheets and programming languages to organize and analyze data" | Literally the stack: Excel pivot dashboard + SQL + Python, per the job's own toolset |

## Step-by-step

### 1. Clean and load (Python)
Run `python/clean_and_analyze.py`. It will:
- Load the raw CSV, standardize column names/types, parse dates
- Flag and report data-quality issues (don't silently drop rows — document what you found, that's the "identify anomalies" bullet)
- Derive metrics: `CTR = clicks/impressions`, `CPA = spend/conversions`, `ROAS = revenue/spend`
- Export a cleaned CSV (`cleaned_ads_data.csv`) for SQL loading, and a few PNG charts
- Fit a simple linear model per platform (`revenue ~ spend`) to get an estimated marginal
  return on ad spend — this is the "quantify business impact" number

### 2. Analyze (SQL)
Load `cleaned_ads_data.csv` into SQLite (one line: `sqlite3 ads.db` then `.import`) or Postgres,
then run `sql/analysis_queries.sql`. It covers:
- ROAS and CPA ranked by platform and campaign objective
- Month-over-month spend/revenue trend using window functions
- Top and bottom 5 campaigns by ROAS (with a minimum spend floor so you're not ranking noise)
- A "would a $10k shift in budget from the worst to the best platform have paid off"
  back-of-envelope query using the average ROAS

### 3. Present (Excel)
Bring `cleaned_ads_data.csv` into Excel and build:
- A PivotTable: Platform × Month, values = Spend, Revenue, ROAS
- A PivotChart next to it (line chart of ROAS by month per platform)
- A slicer for `objective` or `country` so a reviewer can filter live
- One formula-driven "what-if" cell: `=Budget_Input * ROAS_Google` vs `=Budget_Input * ROAS_Meta`
  so a stakeholder can type in a hypothetical reallocation and see projected revenue change instantly

### 4. Write the memo
One page. Structure:
1. **What we looked at** (1 sentence)
2. **Three findings** (each: a number, not an adjective — "Google Search campaigns return ₹4.20 per ₹1 spent vs ₹2.10 for TikTok Awareness campaigns")
3. **One recommendation** ("shift X% of TikTok awareness budget to Google Search")
4. **One caveat** (what the data can't tell you — no info on brand-lift, attribution window, seasonality controls, etc. — showing you know the limits of your own analysis is exactly what "navigate ambiguous tasks" is testing for)

## What this project demonstrates in an interview
- You can go from raw, messy data to a stakeholder-ready number, using exactly Google's
  stated toolset (spreadsheets + SQL + Python) — no unnecessary ML.
- You show data-quality judgment, not just a query dump.
- You end on a decision, not a chart — apprenticeship interviewers are checking for
  "can this person work with an ambiguous ask and produce something a team can act on."
