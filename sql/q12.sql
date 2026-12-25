-- Q12: Experiment - Night orders per assigned user since launch, free_delivery vs control, and % lift
-- Denominator is ALL assigned users (including zero-order users), after removing test users.
WITH user_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM clean_delivered_orders
    WHERE is_since_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
),
group_stats AS (
    SELECT
        u.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_orders, 0)) AS total_night_orders,
        SUM(CASE WHEN COALESCE(n.night_orders, 0) > 0 THEN 1 ELSE 0 END) AS users_with_night_order,
        AVG(COALESCE(n.night_orders, 0)::DOUBLE) AS night_orders_per_user
    FROM experiment_users_clean u
    LEFT JOIN user_night_orders n
        ON u.customer_id = n.customer_id
    GROUP BY u.experiment_group
),
pivoted AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_user END) AS fd_rate,
        MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END) AS ctrl_rate
    FROM group_stats
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.users_with_night_order,
    g.total_night_orders,
    ROUND(g.night_orders_per_user, 6) AS night_orders_per_assigned_user,
    ROUND(100.0 * (p.fd_rate - p.ctrl_rate) / p.ctrl_rate, 2) AS free_delivery_lift_pct
FROM group_stats g
CROSS JOIN pivoted p
ORDER BY g.experiment_group DESC;
