-- Q07: City with the most negative contribution margin per night order (since launch)
WITH city_store_cost AS (
    SELECT
        city,
        COUNT(*) AS store_nights,
        SUM(night_store_cost_inr) AS total_night_store_cost_inr
    FROM night_store_nights
    GROUP BY city
),
city_night_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(net_revenue_after_refunds) AS total_net_revenue_after_refunds,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM clean_delivered_orders
    WHERE is_since_launch = TRUE
      AND is_night = TRUE
    GROUP BY city
)
SELECT
    RANK() OVER (
        ORDER BY (o.total_net_revenue - o.total_rider_cost - o.total_packaging_cost - s.total_night_store_cost_inr) / o.night_orders ASC
    ) AS worst_margin_rank,
    o.city,
    o.night_orders,
    s.store_nights,
    ROUND(o.total_net_revenue / o.night_orders, 2) AS avg_net_revenue,
    ROUND(o.total_rider_cost / o.night_orders, 2) AS avg_rider_cost,
    ROUND(o.total_packaging_cost / o.night_orders, 2) AS avg_packaging_cost,
    ROUND(s.total_night_store_cost_inr / o.night_orders, 2) AS avg_night_store_cost,
    ROUND(
        (o.total_net_revenue - o.total_rider_cost - o.total_packaging_cost - s.total_night_store_cost_inr) / o.night_orders,
        2
    ) AS cm_per_night_order_inr,
    ROUND(
        (o.total_net_revenue_after_refunds - o.total_rider_cost - o.total_packaging_cost - s.total_night_store_cost_inr) / o.night_orders,
        2
    ) AS cm_per_night_order_after_refunds_inr
FROM city_night_orders o
INNER JOIN city_store_cost s
    ON o.city = s.city
ORDER BY cm_per_night_order_inr ASC;
