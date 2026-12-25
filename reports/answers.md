# Zippto Night Owl — Answers to the 12 Business Questions

All answers are generated reproducibly by [run_all.py](../run_all.py) using DuckDB (`sql/01_cleaning.sql` + `sql/q01.sql`–`sql/q12.sql`) and independently cross-checked in `pandas` (**27/27 checks passed, 0 mismatches**).

## Shared Definitions
- **Night:** `00:00:00` to `03:59:59 IST` (`order_hour_ist BETWEEN 0 AND 3`). Everything else is **day**.
- **Since launch:** `created_at_ist >= '2026-09-28 00:00:00'` (8 weeks: `2026-09-28` to `2026-11-22` IST, **56 days/nights**).
- **Cleaned orders:** deduplicated, UTC→IST converted, city names standardized, `is_test = FALSE`, `REFUNDED` separated and linked via `order_id` (`-R` stripped), `status = 'DELIVERED'` only.
- **Net revenue (`cost_sheet.json`):** `0.22 × (GMV − discount) + delivery_fee`. Packaging cost = `₹7.00`/order. Rider cost = `₹58` (hrs 0–3), `₹42` (hrs 4–5, 22–23), `₹34` (hrs 6–21).
- **Night store cost (`cost_sheet.json`):** `16 night-enabled stores × 56 nights × ₹2,300 = ₹2,060,800` (separate `CROSS JOIN` grid in `night_store_nights`, including zero-order store-nights; actual count of zero-order store-nights = `0`).

---

## Summary Table

| # | Question | Answer | Query | Assumptions / Alternative Readings |
|---:|---|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** delivered orders (`2026-08-03` to `2026-11-22` IST) | [q01.sql](../sql/q01.sql) | Excludes `3,702` duplicates, `900` test orders, `10,005` refund rows (separated), and `8,661` cancelled orders. |
| 2 | Net GMV (GMV − refunds) by city since launch, ranked | **1. Bengaluru:** ₹32,123,771.74 (33.77%)<br>**2. Mumbai:** ₹29,164,027.49 (30.66%)<br>**3. Gurugram:** ₹17,017,372.66 (17.89%)<br>**4. Hyderabad:** ₹16,815,852.52 (17.68%) | [q02.sql](../sql/q02.sql) | Refunds linked via `REGEXP_REPLACE(order_id, '-R$', '')`; net GMV = gross GMV minus refunded GMV (`₹95,121,024.41` total across 4 cities). |
| 3 | Share of orders since launch that are night orders (%) | **16.8904%** (`29,343` night / `173,726` total orders; `144,383` day) | [q03.sql](../sql/q03.sql) | Based on IST placement hour `0–3` after converting `legacy_pos` UTC timestamps. |
| 4 | Average order value (GMV) of night and day orders since launch | **Night:** ₹475.08<br>**Day:** ₹575.30 | [q04.sql](../sql/q04.sql) | Uses gross GMV before refunds per question prompt. If net GMV after refunds is used: Night = **₹462.16**, Day = **₹564.89**. |
| 5 | On-time % (delivered within promised minutes), night and day, since launch | **Night:** **80.31%** (`23,566 / 29,343`; avg 12.51 vs 15.0 min promised)<br>**Day:** **66.58%** (`96,136 / 144,383`; avg 9.12 vs 10.0 min promised) | [q05.sql](../sql/q05.sql) | `on_time` defined as `delivered_minutes <= promised_minutes` (inclusive). |
| 6 | Contribution margin per order, night and day, since launch | **Night:** **−₹21.52 / order**<br>**Day:** **+₹97.17 / order** | [q06.sql](../sql/q06.sql) | Per `cost_sheet.json` literally (`net_revenue = 0.22*(gmv-discount)+delivery_fee`). Night breakdown: ₹113.71 rev − ₹58.00 rider − ₹7.00 pkg − ₹70.23 store cost. Day breakdown: ₹138.99 rev − ₹34.81 rider − ₹7.00 pkg. **If refunds also reduce goods revenue** (`0.22*(gmv-refunded_gmv-discount)+delivery_fee`): Night = **−₹24.36**, Day = **+₹94.88**. |
| 7 | City with the most negative contribution margin per night order | **Hyderabad: −₹52.14 / night order** (Rank 1 worst)<br>2. Gurugram: −₹50.65<br>3. Mumbai: −₹9.41<br>4. Bengaluru: −₹1.77 | [q07.sql](../sql/q07.sql) | Each city has 4 night-enabled stores × 56 nights = `224` store-nights (`₹515,200` night store cost per city). **After refund deduction:** Hyderabad = **−₹54.67**, Gurugram = **−₹53.49**, Mumbai = **−₹12.34**, Bengaluru = **−₹4.69**. |
| 8 | Night repeat rate (% of night customers since launch with ≥2 night orders) | **85.72%** (`7,687 / 8,968` customers; avg `3.272` night orders/customer) | [q08.sql](../sql/q08.sql) | Delivered non-test night orders since launch (`2026-09-28`–`2026-11-22`). |
| 9 | Refund rate (refunded GMV as % of GMV), night and day, since launch | **Night:** **2.7188%** (`₹378,998.28 / ₹13,940,154.26`)<br>**Day:** **1.8104%** (`₹1,503,782.75 / ₹83,063,651.18`) | [q09.sql](../sql/q09.sql) | As % of **order count** with a refund: Night = **4.6246%** (`1,357 / 29,343`), Day = **2.9920%** (`4,320 / 144,383`). |
| 10 | Duplicate order rows removed | **3,702** total (`1,133` exact full-row copies + `2,569` non-exact differing rows sharing `order_id`) | [q10.sql](../sql/q10.sql) | Across all raw `orders.csv` rows. By status: `3,477` `DELIVERED`, `123` `REFUNDED`, `102` `CANCELLED`. Includes `17` duplicate test rows (`3,460` non-test `DELIVERED` duplicates). |
| 11 | Raw rows with timestamps in UTC | **102,224** raw rows (**30.04%** of `340,249`) | [q11.sql](../sql/q11.sql) | Identified by trailing `'Z'` in `created_at`; matches `source_system = 'legacy_pos'` identically (100% overlap). |
| 12 | Night orders per assigned user since launch (`free_delivery` vs `control`) and % lift | **free_delivery:** `0.746706` (`15,754 / 21,098` users)<br>**control:** `0.650129` (`13,589 / 20,902` users)<br>**Lift:** **+14.85%** | [q12.sql](../sql/q12.sql) | Denominator is ALL assigned users in `experiment_assignment.csv` joined cleanly to `customers.csv` (incl. zero-order users; `0` test users in assignment table). |

---

## Separate Store-Night Cost Calculation (Q6)

- Operating window since launch: `2026-09-28` to `2026-11-22` IST = **56 nights** (exactly 8 weeks).
  *(The 36 raw rows timestamped `2026-11-23` are all `REFUNDED` lag timestamps — zero delivered orders occurred on `2026-11-23`.)*
- Night-enabled stores (`stores.csv`, `night_enabled = TRUE`): **16 stores** (4 per city).
- Total store-nights (`enabled_stores CROSS JOIN nights`): `16 × 56 = 896` store-nights (`0` store-nights with zero delivered orders).
- Night store cost rate (`cost_sheet.json`): `₹2,300` per store-night.
- **Total night store cost:** `896 × ₹2,300 = ₹2,060,800` (`₹70.23` per delivered night order across `29,343` orders).
