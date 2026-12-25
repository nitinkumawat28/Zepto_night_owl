-- Q10: Duplicate order rows removed (with breakdown: exact vs non-exact & by status)
SELECT
    'total_removed' AS category,
    COUNT(*) AS rows_removed
FROM stg_orders_dedup_flagged
WHERE oid_rn > 1
UNION ALL
SELECT
    'exact_full_row_copies' AS category,
    COUNT(*) AS rows_removed
FROM stg_orders_dedup_flagged
WHERE exact_rn > 1
UNION ALL
SELECT
    'non_exact_same_order_id' AS category,
    COUNT(*) AS rows_removed
FROM stg_orders_dedup_flagged
WHERE dedup_action = 'non_exact_same_order_id'
UNION ALL
SELECT
    'status_' || LOWER(status) AS category,
    COUNT(*) AS rows_removed
FROM stg_orders_dedup_flagged
WHERE oid_rn > 1
GROUP BY status
UNION ALL
SELECT
    'test_rows_duplicated' AS category,
    COUNT(*) AS rows_removed
FROM stg_orders_dedup_flagged
WHERE oid_rn > 1 AND is_test = TRUE;
