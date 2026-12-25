-- Q11: Raw rows with timestamps stamped in UTC
SELECT
    COUNT(*) AS raw_total_rows,
    SUM(CASE WHEN is_utc_raw THEN 1 ELSE 0 END) AS utc_raw_rows_by_z_suffix,
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS utc_raw_rows_by_legacy_pos,
    ROUND(100.0 * SUM(CASE WHEN is_utc_raw THEN 1 ELSE 0 END) / COUNT(*), 2) AS utc_share_pct
FROM stg_orders;
