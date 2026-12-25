-- Q06: Contribution margin per order, night and day, since launch
-- Net revenue per cost_sheet.json = 0.22 * (GMV - discount) + delivery_fee
-- Night store cost = 16 night-enabled stores x 56 nights x 2,300 INR (incl. zero-order store-nights)
WITH store_night_cost AS (
    SELECT
        'night' AS daypart,
        COUNT(*) AS store_nights,
        SUM(CASE WHEN night_orders = 0 THEN 1 ELSE 0 END) AS zero_order_store_nights,
        SUM(night_store_cost_inr) AS total_night_store_cost_inr
    FROM night_store_nights
),
by_daypart AS (
    SELECT
        daypart,
        COUNT(*) AS orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(net_revenue_after_refunds) AS total_net_revenue_after_refunds,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM clean_delivered_orders
    WHERE is_since_launch = TRUE
    GROUP BY daypart
)
SELECT
    b.daypart,
    b.orders,
    COALESCE(s.store_nights, 0) AS store_nights,
    COALESCE(s.zero_order_store_nights, 0) AS zero_order_store_nights,
    ROUND(b.total_net_revenue / b.orders, 2) AS avg_net_revenue_per_order,
    ROUND(b.total_rider_cost / b.orders, 2) AS avg_rider_cost_per_order,
    ROUND(b.total_packaging_cost / b.orders, 2) AS avg_packaging_cost_per_order,
    ROUND(COALESCE(s.total_night_store_cost_inr, 0.0), 2) AS total_night_store_cost_inr,
    ROUND(COALESCE(s.total_night_store_cost_inr, 0.0) / b.orders, 2) AS avg_night_store_cost_per_order,
    ROUND(
        (b.total_net_revenue - b.total_rider_cost - b.total_packaging_cost - COALESCE(s.total_night_store_cost_inr, 0.0))
        / b.orders,
        2
    ) AS contribution_margin_per_order_inr,
    ROUND(
        (b.total_net_revenue_after_refunds - b.total_rider_cost - b.total_packaging_cost - COALESCE(s.total_night_store_cost_inr, 0.0))
        / b.orders,
        2
    ) AS cm_per_order_after_refunds_inr
FROM by_daypart b
LEFT JOIN store_night_cost s
    ON b.daypart = s.daypart
ORDER BY b.daypart DESC;
