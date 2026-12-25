-- Q09: Refund rate (refunded GMV as % of GMV), night and day, since launch
SELECT
    daypart,
    COUNT(*) AS orders,
    SUM(CASE WHEN has_refund THEN 1 ELSE 0 END) AS refunded_orders,
    ROUND(SUM(gmv), 2) AS total_gmv_inr,
    ROUND(SUM(refunded_gmv), 2) AS total_refunded_gmv_inr,
    ROUND(100.0 * SUM(refunded_gmv) / SUM(gmv), 4) AS refund_rate_gmv_pct,
    ROUND(100.0 * SUM(CASE WHEN has_refund THEN 1 ELSE 0 END) / COUNT(*), 4) AS refund_order_share_pct
FROM clean_delivered_orders
WHERE is_since_launch = TRUE
GROUP BY daypart
ORDER BY daypart DESC;
