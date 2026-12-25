-- Q04: Average order value (GMV) of night and day orders since launch
SELECT
    daypart,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS total_gmv_inr,
    ROUND(AVG(gmv), 2) AS avg_order_value_gmv_inr,
    ROUND(AVG(net_gmv), 2) AS avg_net_gmv_after_refunds_inr
FROM clean_delivered_orders
WHERE is_since_launch = TRUE
GROUP BY daypart
ORDER BY daypart DESC;
