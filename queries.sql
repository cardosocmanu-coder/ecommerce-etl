-- ============================================================
-- E-commerce Sales Analytics — SQL Queries
-- Database: sales_analytics.db (SQLite)
-- Author: Emanuelle Cardoso
-- ============================================================


-- ── 1. Revenue & Margin KPIs (Current Year vs Prior Year) ───
SELECT
    year,
    SUM(net_revenue)                                      AS total_revenue,
    SUM(gross_margin)                                     AS total_margin,
    ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct,
    COUNT(DISTINCT order_id)                              AS total_orders,
    ROUND(AVG(net_revenue), 2)                            AS avg_ticket
FROM fact_sales
WHERE status = 'Delivered'
GROUP BY year
ORDER BY year;


-- ── 2. Monthly Revenue Trend with MoM Growth ────────────────
WITH monthly AS (
    SELECT
        year,
        month,
        month_name,
        SUM(net_revenue) AS revenue
    FROM fact_sales
    WHERE status = 'Delivered'
    GROUP BY year, month, month_name
)
SELECT
    year,
    month,
    month_name,
    revenue,
    LAG(revenue) OVER (ORDER BY year, month)                        AS prev_month_revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY year, month))
        / LAG(revenue) OVER (ORDER BY year, month) * 100, 1
    )                                                               AS mom_growth_pct
FROM monthly
ORDER BY year, month;


-- ── 3. Category Performance Ranking ─────────────────────────
SELECT
    category,
    COUNT(DISTINCT order_id)                              AS orders,
    SUM(units_sold)                                       AS units,
    ROUND(SUM(net_revenue), 2)                            AS revenue,
    ROUND(SUM(gross_margin), 2)                           AS margin,
    ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct,
    ROUND(AVG(discount_pct) * 100, 1)                    AS avg_discount_pct,
    RANK() OVER (ORDER BY SUM(net_revenue) DESC)          AS revenue_rank
FROM fact_sales
WHERE status = 'Delivered'
GROUP BY category
ORDER BY revenue DESC;


-- ── 4. Channel Mix by Quarter ────────────────────────────────
SELECT
    year,
    quarter,
    channel,
    ROUND(SUM(net_revenue), 2)                                       AS revenue,
    ROUND(
        SUM(net_revenue) * 100.0
        / SUM(SUM(net_revenue)) OVER (PARTITION BY year, quarter), 1
    )                                                                AS channel_share_pct
FROM fact_sales
WHERE status = 'Delivered'
GROUP BY year, quarter, channel
ORDER BY year, quarter, revenue DESC;


-- ── 5. Regional Heatmap — Margin by Region and Category ──────
SELECT
    region,
    category,
    ROUND(SUM(net_revenue), 2)                            AS revenue,
    ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct,
    COUNT(DISTINCT order_id)                              AS orders
FROM fact_sales
WHERE status = 'Delivered'
GROUP BY region, category
ORDER BY region, revenue DESC;


-- ── 6. Order Status Funnel ───────────────────────────────────
SELECT
    status,
    COUNT(*)                                                    AS orders,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1)         AS share_pct,
    ROUND(SUM(gross_revenue), 2)                                AS gross_revenue,
    ROUND(SUM(net_revenue), 2)                                  AS net_revenue
FROM fact_sales
GROUP BY status
ORDER BY orders DESC;


-- ── 7. Customer Retention Proxy (Repeat Purchase Rate) ───────
WITH customer_orders AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS total_orders
    FROM fact_sales
    WHERE status = 'Delivered'
    GROUP BY customer_id
)
SELECT
    CASE
        WHEN total_orders = 1 THEN '1 order (new)'
        WHEN total_orders BETWEEN 2 AND 3 THEN '2-3 orders'
        WHEN total_orders BETWEEN 4 AND 6 THEN '4-6 orders'
        ELSE '7+ orders (loyal)'
    END                           AS customer_segment,
    COUNT(*)                      AS customers,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM customer_orders
GROUP BY customer_segment
ORDER BY customers DESC;


-- ── 8. Top 10 High-Margin Days ───────────────────────────────
SELECT
    DATE(order_date)                                      AS date,
    weekday,
    COUNT(DISTINCT order_id)                              AS orders,
    ROUND(SUM(net_revenue), 2)                            AS revenue,
    ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct
FROM fact_sales
WHERE status = 'Delivered'
GROUP BY DATE(order_date), weekday
ORDER BY margin_pct DESC
LIMIT 10;
