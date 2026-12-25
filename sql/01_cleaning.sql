-- =============================================================================
-- 01_cleaning.sql
-- Zippto Night Owl - Raw Ingestion, Auditing, and Cleaning Pipeline (DuckDB)
-- Never modifies raw CSV/JSON files. All timestamps converted to IST BEFORE
-- any launch or night/day filter.
-- =============================================================================

-- 1. Load raw tables (all VARCHAR for timestamps/IDs where needed to preserve exact raw strings)
CREATE OR REPLACE TABLE raw_orders AS
SELECT
    order_id,
    customer_id,
    store_id,
    rider_id,
    city,
    created_at,
    source_system,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test
FROM read_csv_auto('orders.csv', types={'created_at': 'VARCHAR'});

CREATE OR REPLACE TABLE raw_customers AS
SELECT * FROM read_csv_auto('customers.csv');

CREATE OR REPLACE TABLE raw_stores AS
SELECT * FROM read_csv_auto('stores.csv');

CREATE OR REPLACE TABLE raw_riders AS
SELECT * FROM read_csv_auto('riders.csv');

CREATE OR REPLACE TABLE raw_experiment_assignment AS
SELECT * FROM read_csv_auto('experiment_assignment.csv');

CREATE OR REPLACE TABLE raw_cost_rider_by_hour AS
SELECT * FROM read_csv_auto('cost_rider_by_hour.csv');

-- 2. Stage standardized orders (BEFORE deduplication and filtering)
--    - Identify UTC rows: created_at ends with 'Z' (100% legacy_pos)
--    - Convert UTC timestamps to IST (+5 hours 30 minutes)
--    - Standardize city spellings (trim + lowercase mapping)
--    - Extract base_order_id by stripping '-R' suffix on REFUNDED rows
CREATE OR REPLACE TABLE stg_orders AS
WITH parsed AS (
    SELECT
        order_id,
        REGEXP_REPLACE(order_id, '-R$', '') AS base_order_id,
        customer_id,
        store_id,
        rider_id,
        city AS raw_city,
        CASE LOWER(TRIM(city))
            WHEN 'bengaluru' THEN 'Bengaluru'
            WHEN 'bangalore' THEN 'Bengaluru'
            WHEN 'blr'       THEN 'Bengaluru'
            WHEN 'mumbai'    THEN 'Mumbai'
            WHEN 'bombay'    THEN 'Mumbai'
            WHEN 'gurugram'  THEN 'Gurugram'
            WHEN 'gurgaon'   THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad'
            WHEN 'hyd'       THEN 'Hyderabad'
            ELSE 'UNKNOWN'
        END AS city,
        created_at AS raw_created_at,
        source_system,
        ENDS_WITH(TRIM(created_at), 'Z') AS is_utc_raw,
        CASE
            WHEN ENDS_WITH(TRIM(created_at), 'Z')
                THEN strptime(REPLACE(REPLACE(TRIM(created_at), 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%M:%S')
                     + INTERVAL 5 HOUR + INTERVAL 30 MINUTE
            ELSE strptime(REPLACE(TRIM(created_at), 'T', ' '), '%Y-%m-%d %H:%M:%S')
        END AS created_at_ist,
        status,
        CAST(gmv AS DOUBLE) AS gmv,
        CAST(discount AS DOUBLE) AS discount,
        CAST(delivery_fee AS DOUBLE) AS delivery_fee,
        promo_code,
        CAST(promised_minutes AS INTEGER) AS promised_minutes,
        CAST(delivered_minutes AS DOUBLE) AS delivered_minutes,
        CAST(is_test AS BOOLEAN) AS is_test
    FROM raw_orders
)
SELECT
    *,
    EXTRACT(HOUR FROM created_at_ist)::INTEGER AS order_hour_ist,
    CAST(created_at_ist AS DATE) AS order_date_ist,
    (EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3) AS is_night,
    (created_at_ist >= TIMESTAMP '2026-09-28 00:00:00') AS is_since_launch
FROM parsed;

-- 3. Deduplicate in two explicit stages so exact + non-exact == total removed:
--    Stage A: mark exact full-row duplicates (exact_rn > 1)
--    Stage B: among exact-deduplicated rows, mark differing rows sharing order_id (oid_rn > 1)
--             Prefer source_system = 'app' over 'legacy_pos' (same IST instant, app is native IST source)
--             Tie-break deterministically by canonical city and raw_created_at.
CREATE OR REPLACE TABLE stg_orders_dedup_flagged AS
WITH exact_flagged AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY
                order_id, customer_id, store_id, rider_id, raw_city,
                raw_created_at, source_system, status, gmv, discount,
                delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test
            ORDER BY
                CASE WHEN source_system = 'app' THEN 0 ELSE 1 END,
                CASE WHEN raw_city = city THEN 0 ELSE 1 END,
                raw_created_at,
                raw_city
        ) AS exact_rn
    FROM stg_orders
),
oid_flagged AS (
    SELECT
        *,
        CASE
            WHEN exact_rn = 1 THEN
                ROW_NUMBER() OVER (
                    PARTITION BY order_id, exact_rn
                    ORDER BY
                        CASE WHEN source_system = 'app' THEN 0 ELSE 1 END,
                        CASE WHEN raw_city = city THEN 0 ELSE 1 END,
                        raw_created_at,
                        raw_city
                )
            ELSE 0
        END AS oid_rn_among_unique
    FROM exact_flagged
)
SELECT
    *,
    CASE
        WHEN exact_rn > 1 THEN 'exact_full_row_copy'
        WHEN oid_rn_among_unique > 1 THEN 'non_exact_same_order_id'
        ELSE 'keep'
    END AS dedup_action,
    CASE WHEN exact_rn = 1 AND oid_rn_among_unique = 1 THEN 1 ELSE 2 END AS oid_rn
FROM oid_flagged;

CREATE OR REPLACE TABLE orders_dedup AS
SELECT
    order_id,
    base_order_id,
    customer_id,
    store_id,
    rider_id,
    city,
    created_at_ist,
    order_date_ist,
    order_hour_ist,
    is_night,
    is_since_launch,
    source_system,
    is_utc_raw,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test
FROM stg_orders_dedup_flagged
WHERE oid_rn = 1;

-- 4. Separate deduplicated refunds (linked via base_order_id = original order_id)
CREATE OR REPLACE TABLE refunds_clean AS
SELECT
    base_order_id AS order_id,
    order_id AS refund_order_id,
    created_at_ist AS refunded_at_ist,
    ABS(gmv) AS refunded_gmv,
    gmv AS refund_gmv_signed
FROM orders_dedup
WHERE status = 'REFUNDED'
  AND is_test = FALSE;

-- 5. Clean non-test orders (DELIVERED + CANCELLED, excluding REFUNDED rows and test rows)
CREATE OR REPLACE TABLE orders_non_test AS
SELECT *
FROM orders_dedup
WHERE status <> 'REFUNDED'
  AND is_test = FALSE;

-- 6. Clean delivered orders with linked refund amount and unit economics
--    Note: refunds_clean is guaranteed 1 row per order_id (verified in audit).
--    Net revenue per cost_sheet.json: 0.22 * (gmv - discount) + delivery_fee
--    Packaging cost: 7.0 INR per order
--    Rider cost: joined by order_hour_ist from cost_rider_by_hour.csv
CREATE OR REPLACE TABLE clean_delivered_orders AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.created_at_ist,
    o.order_date_ist,
    o.order_hour_ist,
    o.is_night,
    CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS daypart,
    o.is_since_launch,
    o.source_system,
    o.status,
    o.gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    (o.delivered_minutes <= o.promised_minutes) AS is_on_time,
    COALESCE(r.refunded_gmv, 0.0) AS refunded_gmv,
    (r.order_id IS NOT NULL) AS has_refund,
    (o.gmv - COALESCE(r.refunded_gmv, 0.0)) AS net_gmv,
    -- Cost sheet formulas
    (0.22 * (o.gmv - o.discount) + o.delivery_fee) AS net_revenue,
    (0.22 * (o.gmv - COALESCE(r.refunded_gmv, 0.0) - o.discount) + o.delivery_fee) AS net_revenue_after_refunds,
    rc.rider_cost_per_order AS rider_cost,
    7.0 AS packaging_cost,
    s.night_enabled
FROM orders_non_test o
LEFT JOIN refunds_clean r
    ON o.order_id = r.order_id
LEFT JOIN raw_cost_rider_by_hour rc
    ON o.order_hour_ist = rc.hour
LEFT JOIN raw_stores s
    ON o.store_id = s.store_id
WHERE o.status = 'DELIVERED';

-- 7. Clean experiment assignment (remove any test users if present)
CREATE OR REPLACE TABLE experiment_users_clean AS
SELECT
    e.customer_id,
    e.experiment_group,
    e.assigned_at,
    c.city,
    c.signup_date
FROM raw_experiment_assignment e
INNER JOIN raw_customers c
    ON e.customer_id = c.customer_id
WHERE e.customer_id <> 'C_TEST_QA';

-- 8. Full store-nights grid since launch (16 night-enabled stores x every operating night)
--    Using calendar dates from min to max delivered order date since launch (2026-09-28 .. 2026-11-22 = 56 nights).
CREATE OR REPLACE TABLE night_store_nights AS
WITH date_bounds AS (
    SELECT
        DATE '2026-09-28' AS start_date,
        MAX(order_date_ist) AS end_date
    FROM clean_delivered_orders
    WHERE is_since_launch = TRUE
),
nights AS (
    SELECT CAST(gs.d AS DATE) AS night_date
    FROM date_bounds,
    GENERATE_SERIES(start_date, end_date, INTERVAL 1 DAY) AS gs(d)
),
enabled_stores AS (
    SELECT store_id, city
    FROM raw_stores
    WHERE night_enabled = TRUE
),
night_order_counts AS (
    SELECT
        store_id,
        order_date_ist AS night_date,
        COUNT(*) AS night_orders
    FROM clean_delivered_orders
    WHERE is_since_launch = TRUE
      AND is_night = TRUE
    GROUP BY store_id, order_date_ist
)
SELECT
    es.store_id,
    es.city,
    n.night_date,
    COALESCE(noc.night_orders, 0) AS night_orders,
    2300.0 AS night_store_cost_inr
FROM enabled_stores es
CROSS JOIN nights n
LEFT JOIN night_order_counts noc
    ON es.store_id = noc.store_id
   AND n.night_date = noc.night_date;

-- 9. Audit summary table for automated validation & reporting
CREATE OR REPLACE TABLE dq_audit AS
SELECT 'raw_orders' AS metric, COUNT(*)::BIGINT AS value FROM raw_orders
UNION ALL
SELECT 'exact_duplicate_rows', COUNT(*)::BIGINT FROM stg_orders_dedup_flagged WHERE exact_rn > 1
UNION ALL
SELECT 'non_exact_order_id_duplicate_rows', COUNT(*)::BIGINT FROM stg_orders_dedup_flagged WHERE dedup_action = 'non_exact_same_order_id'
UNION ALL
SELECT 'total_duplicate_rows_removed', COUNT(*)::BIGINT FROM stg_orders_dedup_flagged WHERE oid_rn > 1
UNION ALL
SELECT 'utc_raw_rows', COUNT(*)::BIGINT FROM stg_orders WHERE is_utc_raw = TRUE
UNION ALL
SELECT 'orders_after_dedup', COUNT(*)::BIGINT FROM orders_dedup
UNION ALL
SELECT 'test_rows_removed_after_dedup', COUNT(*)::BIGINT FROM orders_dedup WHERE is_test = TRUE
UNION ALL
SELECT 'refund_rows_separated_after_dedup', COUNT(*)::BIGINT FROM orders_dedup WHERE status = 'REFUNDED' AND is_test = FALSE
UNION ALL
SELECT 'cancelled_rows_excluded_after_dedup', COUNT(*)::BIGINT FROM orders_dedup WHERE status = 'CANCELLED' AND is_test = FALSE
UNION ALL
SELECT 'clean_delivered_orders', COUNT(*)::BIGINT FROM clean_delivered_orders
UNION ALL
SELECT 'unmatched_refunds', COUNT(*)::BIGINT FROM refunds_clean r LEFT JOIN clean_delivered_orders d ON r.order_id = d.order_id WHERE d.order_id IS NULL
UNION ALL
SELECT 'night_store_nights_total', COUNT(*)::BIGINT FROM night_store_nights
UNION ALL
SELECT 'night_store_nights_zero_orders', COUNT(*)::BIGINT FROM night_store_nights WHERE night_orders = 0
UNION ALL
SELECT 'night_store_cost_total_inr', SUM(night_store_cost_inr)::BIGINT FROM night_store_nights;
