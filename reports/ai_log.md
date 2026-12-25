# AI Work Log — Zippto Night Owl

## What was done
1. **Step 1 — Profile:** Read [questions.md](../questions.md), [README.md](../README.md), [cost_sheet.json](../cost_sheet.json), [cost_rider_by_hour.csv](../cost_rider_by_hour.csv), and [stores.csv](../stores.csv). Profiled all 6 CSV tables (`orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`) for schema, row counts, key uniqueness, date ranges, nulls, and categorical values.
2. **Step 2 — Clean:** Installed `duckdb 2.0.1` and authored [sql/01_cleaning.sql](../sql/01_cleaning.sql) to ingest raw data without editing any source file, convert UTC (`legacy_pos` / `'Z'` suffix) timestamps to IST **before** filtering, normalize city spellings, perform two-stage deduplication, separate `REFUNDED` rows (`-R` suffix stripped to link to original `order_id`), exclude test rows (`C_TEST_QA`) and cancelled rows, build the full `16 × 56` `night_store_nights` grid, and produce `dq_audit`.
3. **Step 3 — 12 Questions:** Authored [sql/q01.sql](../sql/q01.sql) through [sql/q12.sql](../sql/q12.sql) and [run_all.py](../run_all.py) to rebuild `zippto.duckdb`, run join-safety assertions, execute all 12 queries, and cross-check every metric against an independent `pandas` implementation.
4. **Deliverables:** Wrote [reports/data_quality.md](data_quality.md), [reports/answers.md](answers.md), [reports/results.json](results.json), updated [README.md](../README.md), and added [.gitignore](../.gitignore).

## How results were checked
- **Join multiplication checks:** Verified `COUNT(*)` before and after joins for `clean_delivered_orders` (`316,981` = `316,981`) and `experiment_users_clean` (`42,000` = `42,000`).
- **Row-count reconciliation:** `340,249 − 1,133 − 2,569 − 900 − 10,005 − 8,661 = 316,981` exact.
- **Refund linkage audit:** `0` unmatched refunds (`10,005 / 10,005` matched a `DELIVERED` order after stripping `-R`).
- **Independent cross-check:** `run_all.py` recomputed all 12 questions in `pandas` and asserted agreement across **27 numeric checks** — all **27/27 PASSED** with zero mismatches (max rounding diff ≤ 0.005).

## Mistakes found & fixed during the work
1. **Refund key discovery (Step 1):** Documentation said refunds are "linked by `order_id`", but raw `REFUNDED` rows use a `-R` suffix (e.g., `O0306630-R`). Caught during profiling; fixed by stripping `-R` via `REGEXP_REPLACE(order_id, '-R$', '')`.
2. **Helper column inside `drop_duplicates()` (Step 2 exploration):** In a quick exploratory Python snippet, adding `is_exact_dup` before calling `drop_duplicates()` caused exact-dup rows to stay separate in the follow-up printout. Caught immediately and re-ran cleanly without the helper column.
3. **Non-deterministic `exact_rn` vs `oid_rn` overlap in `sql/01_cleaning.sql` (Step 3 first run):** On the first run of `run_all.py`, `exact_duplicate_rows` (`1,133`) + `non_exact_order_id_duplicate_rows` (`2,835`) summed to `3,968` instead of `3,702` because `ROW_NUMBER()` for `exact_rn` used a non-unique `ORDER BY order_id`, picking a different survivor than `oid_rn`. Caught immediately from the audit table, refactored into a clean two-stage CTE (`exact_flagged` → `oid_flagged` over `exact_rn = 1`), and re-ran `run_all.py` so `1,133 + 2,569 = 3,702` exactly.

## AI judgment

### Where AI helped
- Profiled all 6 raw CSV tables, `cost_sheet.json`, `questions.md`, and `README.md`, and flagged the `-R` refund `order_id` suffix and UTC/IST mix.
- Wrote the DuckDB cleaning pipeline ([sql/01_cleaning.sql](../sql/01_cleaning.sql)), the 12 question queries ([sql/q01.sql](../sql/q01.sql)–[sql/q12.sql](../sql/q12.sql)), and [run_all.py](../run_all.py) with automated `pandas` cross-checks and join-safety checks.
- Built the unit economics and experiment readout scripts ([build_m2_m4_m5.py](../build_m2_m4_m5.py)), the offline HTML dashboard ([build_dashboard.py](../build_dashboard.py)), the Streamlit app ([app.py](../app.py)), the Power BI star-schema export ([export_powerbi_data.py](../export_powerbi_data.py)), and the PDF report builder ([build_report_pdf.py](../build_report_pdf.py)).
- Drafted [reports/data_quality.md](data_quality.md), [reports/unit_economics.md](unit_economics.md), [reports/answers.md](answers.md), [reports/experiment_readout.md](experiment_readout.md), [reports/cfo_memo.md](cfo_memo.md), and [README.md](../README.md).

### How it was checked
- **Automated `pandas` cross-check:** `run_all.py` recomputed all 12 questions independently in `pandas` and passed **27/27 checks** with zero mismatches.
- **Row-count reconciliation:** Verified `340,249 − 1,133 − 2,569 − 900 − 10,005 − 8,661 = 316,981` delivered orders, `0` unmatched refunds, and identical pre-/post-join row counts.
- **Verification rerun (`python run_all.py`):** Exited `0` — rebuilt `zippto.duckdb`, verified join counts (`clean_delivered_orders = 316,981` pre = post; `experiment_users_clean = 42,000` pre = post), reconciled `340,249 → 316,981`, confirmed `0` unmatched refunds, and passed all **27/27 DuckDB ↔ `pandas` cross-checks** with zero mismatches (max rounding diff `0.004998`).

### Where AI was wrong
- The report claimed that halving night stores (4 → 2) would make Gurugram and Hyderabad profitable. Its own figures show they still lose **₹7,780** (`−₹1.49/order`) and **₹6,296** (`−₹1.24/order`) at the current blended fee even at 100% order retention. Claude found this in review, and it was corrected across [reports/unit_economics.md](unit_economics.md), [reports/cfo_memo.md](cfo_memo.md), [app.py](../app.py), [README.md](../README.md), and the PDF report.
