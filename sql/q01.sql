-- Q01: Delivered orders after cleaning (all 16 weeks)
SELECT
    COUNT(*) AS delivered_orders_all_16_weeks,
    MIN(order_date_ist) AS min_order_date_ist,
    MAX(order_date_ist) AS max_order_date_ist
FROM clean_delivered_orders;
