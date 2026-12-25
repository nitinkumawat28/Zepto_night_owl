-- Q03: Share of orders since launch that are night orders (%)
SELECT
    COUNT(*) AS total_orders_since_launch,
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    SUM(CASE WHEN NOT is_night THEN 1 ELSE 0 END) AS day_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
FROM clean_delivered_orders
WHERE is_since_launch = TRUE;
