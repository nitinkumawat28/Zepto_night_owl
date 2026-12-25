-- Q08: Night repeat rate (% of night customers since launch with >= 2 night orders)
WITH cust_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM clean_delivered_orders
    WHERE is_since_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct,
    ROUND(AVG(night_orders), 3) AS avg_night_orders_per_night_customer
FROM cust_night;
