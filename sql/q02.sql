-- Q02: Net GMV (GMV minus refunds) by city since launch, ranked
WITH city_totals AS (
    SELECT
        city,
        COUNT(*) AS delivered_orders,
        ROUND(SUM(gmv), 2) AS gross_gmv_inr,
        ROUND(SUM(refunded_gmv), 2) AS refunded_gmv_inr,
        ROUND(SUM(net_gmv), 2) AS net_gmv_inr
    FROM clean_delivered_orders
    WHERE is_since_launch = TRUE
    GROUP BY city
)
SELECT
    RANK() OVER (ORDER BY net_gmv_inr DESC) AS rank,
    city,
    delivered_orders,
    gross_gmv_inr,
    refunded_gmv_inr,
    net_gmv_inr,
    ROUND(100.0 * net_gmv_inr / SUM(net_gmv_inr) OVER (), 2) AS share_of_net_gmv_pct
FROM city_totals
ORDER BY rank;
