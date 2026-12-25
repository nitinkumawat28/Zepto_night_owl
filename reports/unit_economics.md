# Unit Economics Report — Zippto Night Owl (M2)

All figures are computed on **cleaned, delivered, non-test orders since launch** (`2026-09-28` to `2026-11-22` IST, **56 days/nights**) using [build_m2_m4_m5.py](../build_m2_m4_m5.py) and DuckDB (`zippto.duckdb`).

> **Are night orders margin-positive?**
> **No — on a fully loaded basis** (`−₹21.52/order`, or `−₹631,513` total across 8 weeks).
> **Yes — on a variable basis** (`+₹48.71/order` before the `₹2,300`/store-night fixed cost). The night loss is caused by **low order density against fixed store overhead**, not negative order-level unit economics.

---

## 1. Contribution Margin Waterfall by Hour Band (Since Launch)

Formula from [cost_sheet.json](../cost_sheet.json): `Net Revenue = 0.22 × (GMV − discount) + delivery_fee`.  
*(Note: No orders occurred in hours `04:00–05:59 IST` during the dataset window.)*

| Hour Band | Orders | Avg GMV | Avg Discount | Avg Delivery Fee | **Avg Net Revenue** | − Rider Cost | − Packaging | − Night Store Cost | **CM / Order** | CM / Order (after refunds) | Total CM (INR) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **00–03 Night** | 29,343 | ₹475.08 | ₹10.84 | ₹11.58 | **₹113.71** | ₹58.00 | ₹7.00 | ₹70.23 | **−₹21.52** | −₹24.36 | **−₹631,513** |
| **06–21 Core Day** | 129,727 | ₹575.28 | ₹11.73 | ₹15.00 | **₹138.98** | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.98** | +₹95.70 | **+₹12,710,941** |
| **22–23 Late Eve** | 14,656 | ₹575.48 | ₹11.74 | ₹15.00 | **₹139.02** | ₹42.00 | ₹7.00 | ₹0.00 | **+₹90.02** | +₹87.68 | **+₹1,319,373** |

*(Fixed night store cost = `16 night-enabled stores × 56 nights × ₹2,300 = ₹2,060,800`, spread across `29,343` delivered night orders = `₹70.23/order`. Zero store-nights had zero orders.)*

---

## 2. Contribution Margin by Hour Band × City (Since Launch)

| Hour Band | City | Orders | Avg GMV | Avg Net Rev | Rider | Pkg | Store Cost | **CM / Order** | Total CM (INR) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 00–03 Night | **Hyderabad** | 5,061 | ₹478.21 | ₹114.65 | ₹58.00 | ₹7.00 | ₹101.80 | **−₹52.14** | −₹263,896 |
| 00–03 Night | **Gurugram** | 5,239 | ₹471.39 | ₹112.68 | ₹58.00 | ₹7.00 | ₹98.34 | **−₹50.65** | −₹265,380 |
| 00–03 Night | **Mumbai** | 8,973 | ₹472.94 | ₹113.01 | ₹58.00 | ₹7.00 | ₹57.42 | **−₹9.41** | −₹84,422 |
| 00–03 Night | **Bengaluru** | 10,070 | ₹477.32 | ₹114.39 | ₹58.00 | ₹7.00 | ₹51.16 | **−₹1.77** | −₹17,816 |
| 06–21 Core Day | Hyderabad | 23,025 | ₹574.43 | ₹138.78 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.78** | +₹2,251,309 |
| 06–21 Core Day | Mumbai | 39,821 | ₹574.83 | ₹138.91 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.91** | +₹3,898,851 |
| 06–21 Core Day | Bengaluru | 43,722 | ₹574.87 | ₹138.91 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.91** | +₹4,280,655 |
| 06–21 Core Day | Gurugram | 23,159 | ₹577.67 | ₹139.46 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹98.46** | +₹2,280,126 |
| 22–23 Late Eve | Bengaluru | 4,957 | ₹570.44 | ₹137.85 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹88.85** | +₹440,440 |
| 22–23 Late Eve | Gurugram | 2,611 | ₹575.90 | ₹139.26 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹90.26** | +₹235,676 |
| 22–23 Late Eve | Mumbai | 4,532 | ₹577.30 | ₹139.41 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹90.41** | +₹409,716 |
| 22–23 Late Eve | Hyderabad | 2,556 | ₹581.59 | ₹140.37 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹91.37** | +₹233,540 |

---

## 3. Night Variable Margin vs. Fixed Store Cost (Break-Even Analysis)

Every city has identical fixed night store overhead (`4 stores × 56 nights × ₹2,300 = ₹515,200`).

| City | Night Orders | Variable CM / Order | Total Variable CM | Fixed Store Cost | Net Night CM | Orders/Store-Night | Break-Even Orders/Store-Night |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 10,070 | +₹49.39 | ₹497,384 | ₹515,200 | −₹17,816 | 45.0 | **46.6** |
| **Mumbai** | 8,973 | +₹48.01 | ₹430,778 | ₹515,200 | −₹84,422 | 40.1 | **47.9** |
| **Gurugram** | 5,239 | +₹47.68 | ₹249,820 | ₹515,200 | −₹265,380 | 23.4 | **48.2** |
| **Hyderabad** | 5,061 | +₹49.65 | ₹251,304 | ₹515,200 | −₹263,896 | 22.6 | **46.3** |

**Key takeaway:** All 4 cities earn **+₹47.68 to +₹49.65** in variable contribution margin per night order. **Bengaluru is ~3.6% from break-even**, whereas **Gurugram and Hyderabad run at ~half the required density** (`23` vs `46–48` orders/store-night). **Halving stores alone (4 → 2) does *not* make them profitable** at the current blended fee — even at 100% order retention, both remain slightly negative (`−₹7,780` and `−₹6,296`). Profitability requires pairing consolidation with restoring the ₹25 delivery fee (holding ≥81% order retention).

---

## 4. Consolidation Sensitivity: Halving Night Stores (4 → 2) in Gurugram & Hyderabad

Fixed night store cost drops from `4 × 56 × ₹2,300 = ₹515,200` to `2 × 56 × ₹2,300 = ₹257,600`.

| City | Order-Retention Assumption | Retained Orders | CM @ Current Blended Fee | CM/Order (Current Fee) | CM if ₹25 Fee Restored* | CM/Order (₹25 Restored)* |
|---|---:|---:|---:|---:|---:|---:|
| **Gurugram** | **100%** (best case) | 5,239 | **−₹7,780** | −₹1.49 | **+₹63,570** | +₹12.13 |
| **Gurugram** | 90% | 4,715 | −₹32,762 | −₹6.95 | **+₹31,453** | +₹6.67 |
| **Gurugram** | 80% | 4,191 | −₹57,744 | −₹13.78 | −₹664 | −₹0.16 |
| **Hyderabad** | **100%** (best case) | 5,061 | **−₹6,296** | −₹1.24 | **+₹60,079** | +₹11.87 |
| **Hyderabad** | 90% | 4,555 | −₹31,427 | −₹6.90 | **+₹28,311** | +₹6.22 |
| **Hyderabad** | 80% | 4,049 | −₹56,557 | −₹13.97 | −₹3,457 | −₹0.85 |

*\*Assumes ₹25 fee is collected on previously waived night orders with the stated share of orders retained.*
