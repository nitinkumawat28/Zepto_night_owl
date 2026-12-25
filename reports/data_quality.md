# Data Quality Report — Zippto Night Owl

All cleaning runs in [sql/01_cleaning.sql](../sql/01_cleaning.sql) via [run_all.py](../run_all.py). **No raw CSV or JSON files were modified.**

## Row-count reconciliation (`orders.csv`)

| Stage | Rows | Delta |
|---|---:|---:|
| Raw `orders.csv` | **340,249** | — |
| Remove exact full-row duplicates | 339,116 | −1,133 |
| Remove differing rows sharing `order_id` | 336,547 | −2,569 |
| **Total duplicates removed** | *(336,547 unique `order_id`s)* | **−3,702** |
| Remove test orders (`is_test = TRUE`, `customer_id = 'C_TEST_QA'`) | 335,647 | −900 |
| Separate `REFUNDED` rows into `refunds_clean` (linked via `-R` stripped `order_id`) | 325,642 | −10,005 |
| Exclude `CANCELLED` orders | **316,981** | −8,661 |
| **Final `clean_delivered_orders` (16 weeks)** | **316,981** | — |

Join-safety checks passed with zero row multiplication:
- `clean_delivered_orders`: `316,981` pre-join = `316,981` post-join (after left-joining `refunds_clean`, `cost_rider_by_hour`, and `stores`).
- `experiment_users_clean`: `42,000` pre-join = `42,000` post-join (after inner-joining `customers` and excluding `C_TEST_QA`).

## Issues found and fixes applied

| # | Issue | Rows affected | Detection | Fix |
|---|---|---:|---|---|
| 1 | **Exact full-row duplicate orders** | 1,133 (`1,053` delivered, `42` refunded, `38` cancelled) | `ROW_NUMBER()` over all 15 raw columns | Dropped `exact_rn > 1` in Stage A deduplication. |
| 2 | **Non-exact duplicate `order_id` rows** | 2,569 (`2,424` delivered, `81` refunded, `64` cancelled) | After Stage A, `order_id` still repeated across pairs that differed only in `city` spelling/casing and/or `source_system`/`created_at` (`app` IST vs `legacy_pos` UTC at the exact same instant) | Dropped `oid_rn_among_unique > 1` in Stage B, preferring `source_system = 'app'` over `'legacy_pos'`, then canonical `city`, then deterministic tie-break on `raw_created_at`, `raw_city`. |
| 3 | **Mixed UTC and IST timestamps** | 102,224 raw rows (`30.04%`) | Trailing `'Z'` in `created_at` (100% identical set to `source_system = 'legacy_pos'`; 0 `app` rows end in `'Z'`) | Converted UTC rows to IST (`+5h 30m`) **before** any launch or night/day filter. Verified 0 null timestamps and IST range `2026-08-03 06:00:31` to `2026-11-23 05:03:47` (all 36 rows on `2026-11-23` are `REFUNDED` lag timestamps; delivered orders end `2026-11-22`). |
| 4 | **Inconsistent city spellings** | 13 raw spellings across `orders.csv` | `LOWER(TRIM(city))` mapping | Mapped to 4 canonical names: `Bengaluru` (`bengaluru `, `Bangalore`, `BLR`), `Mumbai` (`Bombay`, `mumbai`), `Gurugram` (`Gurgaon`, `gurugram`), `Hyderabad` (`hyderabad `, `Hyd`). Verified 0 unmapped values and 0 mismatches against `stores.csv`, `riders.csv`, and non-test `customers.csv`. |
| 5 | **Refunds stored as negative GMV rows with `-R` suffix** | 10,128 raw rows (`10,005` unique after dedup) | `status = 'REFUNDED'`, `gmv < 0`, `order_id` ends in `-R` | Stripped trailing `-R` to form `base_order_id`, moved to `refunds_clean` with positive `refunded_gmv = ABS(gmv)`, and left-joined to `clean_delivered_orders`. Verified **0 unmatched refunds** (`10,005/10,005` match a `DELIVERED` order; `66` full, `9,939` partial at 20%–100% of GMV). All refund rows have `discount = 0` and `delivery_fee = 0`. |
| 6 | **Test orders and orphan `customer_id`** | 917 raw rows (`900` unique after dedup: `17` duplicates) | `is_test = TRUE` (all `customer_id = 'C_TEST_QA'`) | Removed from orders and excluded from `experiment_users_clean`. Verified `0` `C_TEST_QA` rows existed in `customers.csv` or `experiment_assignment.csv`. |
| 7 | **Cancelled orders** | 8,793 raw rows (`8,661` unique after dedup) | `status = 'CANCELLED'` (`delivered_minutes` is `NULL`) | Excluded from `clean_delivered_orders` per prompt definition. |
| 8 | **Nulls, impossible values, and delivery times before order times** | 0 violations on delivered orders | Checked `gmv <= 0`, `discount < 0`, `discount > gmv`, `delivery_fee < 0`, `delivered_minutes <= 0`, `promised_minutes <= 0`, orphan `store_id`/`rider_id` | No `delivered_at` timestamp exists in the schema (duration is stored in `delivered_minutes`, ranging `4.0` to `27.0` on delivered orders; nulls appear only on `CANCELLED` and `REFUNDED`). All foreign keys (`store_id`, `rider_id`, non-test `customer_id`) match cleanly. |
