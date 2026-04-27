-- =============================================================================
-- rfm_analysis.sql
-- Customer Segmentation using RFM Analysis
-- Compatible with: SQLite · MySQL · PostgreSQL
-- =============================================================================
-- Run order:
--   1. CREATE TABLE
--   2. (Load data via Python / your DB tool)
--   3. rfm_base      – calculate raw RFM metrics
--   4. rfm_scored    – assign 1-5 scores per metric
--   5. rfm_segments  – label each customer
-- =============================================================================


-- ─────────────────────────────────────────────
-- STEP 1 · Schema
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id   TEXT        NOT NULL,
    customer_id      TEXT        NOT NULL,
    transaction_date DATE        NOT NULL,
    purchase_amount  REAL        NOT NULL,
    product_category TEXT,
    payment_method   TEXT,
    location         TEXT
);


-- ─────────────────────────────────────────────
-- STEP 2 · Raw RFM metrics
-- ─────────────────────────────────────────────
-- Snapshot date = day after the last transaction in the dataset
-- so every customer has at least recency = 1.

CREATE VIEW IF NOT EXISTS rfm_base AS
WITH snapshot AS (
    SELECT DATE(MAX(transaction_date), '+1 day') AS snapshot_date
    FROM transactions
)
SELECT
    t.customer_id,

    -- Recency: days since last purchase (lower = more recent = better)
    CAST(
        JULIANDAY((SELECT snapshot_date FROM snapshot)) -
        JULIANDAY(MAX(t.transaction_date))
    AS INTEGER)                                  AS recency_days,

    -- Frequency: total number of transactions
    COUNT(t.transaction_id)                      AS frequency,

    -- Monetary: total spend, rounded to 2 dp
    ROUND(SUM(t.purchase_amount), 2)             AS monetary_value

FROM transactions t
GROUP BY t.customer_id;


-- ─────────────────────────────────────────────
-- STEP 3 · RFM Scores (1 – 5)
-- ─────────────────────────────────────────────
-- NTILE(5) splits customers into 5 equal buckets.
-- Recency is inverted: shortest recency → score 5 (best).

CREATE VIEW IF NOT EXISTS rfm_scored AS
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary_value,

    -- Recency score: LOWER days = HIGHER score
    (6 - NTILE(5) OVER (ORDER BY recency_days ASC))  AS r_score,

    -- Frequency score: HIGHER count = HIGHER score
    NTILE(5) OVER (ORDER BY frequency ASC)            AS f_score,

    -- Monetary score: HIGHER spend = HIGHER score
    NTILE(5) OVER (ORDER BY monetary_value ASC)       AS m_score

FROM rfm_base;


-- ─────────────────────────────────────────────
-- STEP 4 · Customer Segments
-- ─────────────────────────────────────────────
CREATE VIEW IF NOT EXISTS rfm_segments AS
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary_value,
    r_score,
    f_score,
    m_score,

    -- Combined RFM string (e.g. "554")
    CAST(r_score AS TEXT) || CAST(f_score AS TEXT) || CAST(m_score AS TEXT)
        AS rfm_score,

    -- Segment label
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4
            THEN 'Champions'

        WHEN f_score >= 3 AND m_score >= 3
            THEN 'Loyal Customers'

        WHEN r_score >= 3 AND f_score <= 2
            THEN 'Potential Loyalists'

        WHEN r_score >= 3 AND f_score >= 2 AND m_score >= 2
            THEN 'Recent Customers'

        WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3
            THEN 'At-Risk Customers'

        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4
            THEN 'Cannot Lose Them'

        WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2
            THEN 'Lost Customers'

        ELSE 'Hibernating'
    END AS segment

FROM rfm_scored;


-- ─────────────────────────────────────────────
-- STEP 5 · Useful business queries
-- ─────────────────────────────────────────────

-- 5a. Segment summary (count + avg metrics)
SELECT
    segment,
    COUNT(*)                          AS customer_count,
    ROUND(AVG(recency_days), 1)       AS avg_recency_days,
    ROUND(AVG(frequency), 1)          AS avg_frequency,
    ROUND(AVG(monetary_value), 2)     AS avg_monetary_value,
    ROUND(SUM(monetary_value), 2)     AS total_revenue
FROM rfm_segments
GROUP BY segment
ORDER BY total_revenue DESC;


-- 5b. Top 10 Champions by spend
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary_value,
    rfm_score
FROM rfm_segments
WHERE segment = 'Champions'
ORDER BY monetary_value DESC
LIMIT 10;


-- 5c. At-Risk customers who were high spenders (win-back targets)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary_value
FROM rfm_segments
WHERE segment = 'At-Risk Customers'
  AND monetary_value > (SELECT AVG(monetary_value) FROM rfm_segments)
ORDER BY monetary_value DESC;
