-- Q05: On-time % (delivered within promised minutes), night and day, since launch
SELECT
    daypart,
    COUNT(*) AS orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_minutes,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_minutes
FROM clean_delivered_orders
WHERE is_since_launch = TRUE
GROUP BY daypart
ORDER BY daypart DESC;
