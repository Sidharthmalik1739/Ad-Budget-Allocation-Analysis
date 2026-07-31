-- ============================================================
-- Cross-Platform Ad Spend & ROI Analysis — SQL layer
-- Run against `cleaned_ads_data.csv` loaded into a table `ads`.
--
-- SQLite quick-load:
--   sqlite3 ads.db
--   .mode csv
--   .import cleaned_ads_data.csv ads
-- ============================================================

-- 1. ROAS and CPA by platform overall -------------------------------
SELECT
    platform,
    ROUND(SUM(spend), 2)        AS total_spend,
    ROUND(SUM(revenue), 2)      AS total_revenue,
    ROUND(SUM(revenue) * 1.0 / NULLIF(SUM(spend), 0), 2) AS roas,
    ROUND(SUM(spend) * 1.0 / NULLIF(SUM(conversions), 0), 2) AS cpa
FROM ads
GROUP BY platform
ORDER BY roas DESC;

-- 2. ROAS by platform x campaign objective ---------------------------
SELECT
    platform,
    objective,
    ROUND(SUM(revenue) * 1.0 / NULLIF(SUM(spend), 0), 2) AS roas,
    SUM(spend) AS total_spend
FROM ads
GROUP BY platform, objective
ORDER BY platform, roas DESC;

-- 3. Month-over-month trend, with a window function for % change ----
WITH monthly AS (
    SELECT
        strftime('%Y-%m', date) AS month,
        platform,
        SUM(spend)   AS spend,
        SUM(revenue) AS revenue
    FROM ads
    GROUP BY month, platform
)
SELECT
    month,
    platform,
    spend,
    revenue,
    ROUND(revenue * 1.0 / NULLIF(spend, 0), 2) AS roas,
    ROUND(
        (revenue - LAG(revenue) OVER (PARTITION BY platform ORDER BY month))
        * 100.0 / NULLIF(LAG(revenue) OVER (PARTITION BY platform ORDER BY month), 0),
    1) AS revenue_mom_pct_change
FROM monthly
ORDER BY platform, month;

-- 4. Top and bottom 5 campaigns by ROAS, with a spend floor -----------
-- (Excluding tiny-spend campaigns so we're not ranking on noise —
--  this is the kind of judgment call worth calling out in the memo.)
WITH campaign_perf AS (
    SELECT
        campaign_id,
        campaign_name,
        platform,
        SUM(spend)   AS total_spend,
        SUM(revenue) AS total_revenue,
        SUM(revenue) * 1.0 / NULLIF(SUM(spend), 0) AS roas
    FROM ads
    GROUP BY campaign_id, campaign_name, platform
    HAVING SUM(spend) >= 1000   -- adjust floor once you see real spend distribution
),
ranked AS (
    SELECT *,
        RANK() OVER (ORDER BY roas DESC) AS rank_top,
        RANK() OVER (ORDER BY roas ASC)  AS rank_bottom
    FROM campaign_perf
)
SELECT * FROM ranked WHERE rank_top <= 5
UNION ALL
SELECT * FROM ranked WHERE rank_bottom <= 5
ORDER BY roas DESC;

-- 5. Back-of-envelope: what if we shifted $10k from the worst-ROAS -----
-- platform to the best-ROAS platform, holding each platform's own
-- average ROAS constant? (A first-pass estimate only — flag in the
-- memo that this ignores diminishing returns at higher spend levels;
-- that's what the Python regression slope is for.)
WITH platform_roas AS (
    SELECT
        platform,
        SUM(revenue) * 1.0 / NULLIF(SUM(spend), 0) AS roas
    FROM ads
    GROUP BY platform
),
best_worst AS (
    SELECT
        (SELECT platform FROM platform_roas ORDER BY roas DESC LIMIT 1) AS best_platform,
        (SELECT roas FROM platform_roas ORDER BY roas DESC LIMIT 1)     AS best_roas,
        (SELECT platform FROM platform_roas ORDER BY roas ASC LIMIT 1)  AS worst_platform,
        (SELECT roas FROM platform_roas ORDER BY roas ASC LIMIT 1)      AS worst_roas
)
SELECT
    best_platform, best_roas, worst_platform, worst_roas,
    ROUND(10000 * (best_roas - worst_roas), 2) AS est_revenue_gain_from_10k_shift
FROM best_worst;

-- 6. Device / country breakdown, for the "custom analysis to uncover
--    industry insights" bullet -----------------------------------------
SELECT
    country,
    device,
    ROUND(SUM(revenue) * 1.0 / NULLIF(SUM(spend), 0), 2) AS roas,
    SUM(clicks) * 1.0 / NULLIF(SUM(impressions), 0)      AS ctr
FROM ads
GROUP BY country, device
ORDER BY roas DESC
LIMIT 15;
