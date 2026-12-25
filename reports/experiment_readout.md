# Experiment Readout — Night Free Delivery Test (M4)

Reproducible script: [build_m2_m4_m5.py](../build_m2_m4_m5.py) · Structured output: [m2_m4_results.json](m2_m4_results.json).  
Analysis window: **Weeks 9–16** (`2026-09-28` to `2026-11-22` IST, 56 nights).  
Unit of randomisation & denominator: **ALL 42,000 assigned users** (0 test users in `experiment_assignment.csv`).

---

## 1. Randomisation & SRM Check — **PASS**

- **Sample Ratio Mismatch (SRM):**
  - `free_delivery`: **21,098** (`50.23%`)
  - `control`: **20,902** (`49.77%`)
  - Chi-square (1 df) = `0.9147`, **`p = 0.3389`** → **no SRM detected**.
- **City balance** (chi-square, 3 df = `2.4062`): Bengaluru `50.47%`, Mumbai `50.53%`, Hyderabad `49.97%`, Gurugram `49.54%` free-delivery share.
- **Pre-launch baseline balance (Weeks 1–8, before `2026-09-28`):**
  - Pre-launch orders/user: `3.4076` (FD) vs `3.4141` (ctrl), diff `−0.0065`, 95% CI `[−0.0648, +0.0517]`, `p = 0.8257`.
  - Pre-launch GMV/user: `₹1,961.78` (FD) vs `₹1,972.91` (ctrl), diff `−₹11.13`, 95% CI `[−₹46.19, +₹23.93]`, `p = 0.5337`.
- **Day-order cannibalisation check (Weeks 9–16, non-night orders):**
  - Day orders/user: `3.4539` (FD) vs `3.4213` (ctrl), diff `+0.0326`, 95% CI `[−0.0260, +0.0912]`, `p = 0.2752` → **no statistically significant cannibalisation**.

---

## 2. Treatment Effects (`free_delivery` vs. `control`)

| Metric | Free Delivery | Control | Diff | Lift % | 95% CI | p-value | Significant (α=0.05)? |
|---|---:|---:|---:|---:|---:|---:|---|
| **Conversion** (any night order) | 21.53% | 21.18% | +0.35 pp | +1.67% | [−0.43 pp, +1.14 pp] | 0.3773 | No |
| **Frequency** (night orders / assigned user) | 0.7467 | 0.6501 | +0.0966 | **+14.85%** | [+0.0670, +0.1262] | <0.0001 | **Yes** |
| **Repeat frequency** (orders / converter) | 3.4685 | 3.0703 | +0.3983 | **+12.97%** | [+0.3292, +0.4674] | <0.0001 | **Yes** |
| **AOV** (GMV / night order) | ₹475.54 | ₹474.54 | +₹0.99 | +0.21% | [−₹4.19, +₹6.18] | 0.7072 | No |
| **Delivery fee / night order** | ₹0.00 | ₹25.00 | −₹25.00 | −100.00% | deterministic | exact | Yes (by design) |
| **Variable CM / night order** (excl. fixed store cost) | ₹37.26 | ₹61.99 | **−₹24.73** | **−39.89%** | [−₹25.86, −₹23.59] | <0.0001 | **Yes (negative)** |
| **Variable CM / assigned user** (excl. fixed store cost) | ₹27.82 | ₹40.30 | **−₹12.48** | **−30.96%** | [−₹14.16, −₹10.80] | <0.0001 | **Yes (negative)** |

*(Note: Two-proportion z-test used for conversion; Welch's t-test used for continuous/count metrics. Fixed night store cost is shared across both groups and excluded from the per-user arm comparison.)*

---

## 3. Novelty Effect Check (Week-by-Week Night Orders / Assigned User)

| Week | Free Delivery | Control | Diff | Lift % | p-value |
|---:|---:|---:|---:|---:|---:|
| **W9** (launch) | 0.10840 | 0.07937 | +0.02903 | **+36.57%** | <0.0001 |
| **W10** | 0.10034 | 0.07889 | +0.02145 | **+27.19%** | <0.0001 |
| **W11** | 0.09536 | 0.08511 | +0.01025 | +12.05% | 0.0023 |
| **W12** | 0.09044 | 0.07904 | +0.01140 | +14.42% | 0.0004 |
| **W13** | 0.08830 | 0.08014 | +0.00817 | +10.19% | 0.0112 |
| **W14** | 0.09167 | 0.08148 | +0.01019 | +12.51% | 0.0017 |
| **W15** | 0.08797 | 0.08186 | +0.00611 | +7.47% | 0.0620 (NS) |
| **W16** | 0.08423 | 0.08425 | −0.00002 | **−0.03%** | **0.9940 (NS)** |

**Conclusion:** Weeks 9–16 show **strong evidence of novelty decay**: the free-delivery lift fell sharply after launch weeks (W9 **+36.57%**, W10 **+27.19%**), plateaued around **+10%–14%** in W11–W14, and became statistically indistinguishable from zero in **W15 (+7.47%, `p = 0.0620`)** and **W16 (−0.03%, `p = 0.9940`)**. Because W16 is a single flat week, monitor additional weeks before assuming the true long-run lift is strictly zero. Even at the W11–W14 plateau, however, waiving the ₹25 delivery fee shows **no conversion lift** and **no basket-size lift**, while cutting variable contribution margin by **₹12.48 per assigned user (−30.96%)** over the full 8-week test.
