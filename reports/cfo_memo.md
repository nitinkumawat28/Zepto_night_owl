# CFO Memo — Zippto Night Owl (1 Page)

**To:** Chief Financial Officer, Zippto  
**From:** Senior Data Analyst  
**Date:** 25 December 2026  
**Subject:** Decision on Night Delivery & Free-Delivery Waiver (Weeks 9–16 Review)

---

## Decision

1. **End the night free-delivery waiver immediately.** It generated zero sustained lift by Week 16 while destroying **−₹12.48 per assigned user** in variable contribution margin.
2. **Keep night delivery running in Bengaluru and Mumbai, and consolidate night-enabled stores in Gurugram and Hyderabad from 4 to 2 per city** before any broader expansion.

---

## Three Pieces of Evidence

1. **Free delivery is a margin-destroying novelty effect — not a growth lever.**  
   In a clean 50/50 randomised test (`42,000` users; SRM `p = 0.3389`, balanced city & pre-launch spend), waiving the ₹25 fee showed **no conversion lift** (`21.53%` vs `21.18%`, `p = 0.377`) and **no AOV lift** (`₹475.54` vs `₹474.54`, `p = 0.707`). The headline **+14.85%** frequency lift (`p < 0.0001`) collapsed from **+36.57% in Week 9** to **+7.47% in Week 15 (`p = 0.062`)** and **−0.03% in Week 16 (`p = 0.994`)**. Meanwhile, variable contribution margin fell **−₹24.73 per night order** (`₹37.26` vs `₹61.99`, `−39.9%`) and **−₹12.48 per assigned user** (`−31.0%`, `p < 0.0001`).

2. **Night orders are variable-margin positive; the ₹631.5K loss is a fixed-cost density problem.**  
   Across `29,343` delivered night orders since launch (`16.89%` of total volume), average net revenue (`₹113.71`) covers rider (`₹58.00`) and packaging (`₹7.00`) costs with **+₹48.71/order** left over. Total night CM turns negative (**−₹21.52/order**, or **−₹24.36** after refunds) solely because **₹2,060,800** in fixed store overhead (`16 stores × 56 nights × ₹2,300`, i.e., `₹70.23/order`) sits across insufficient volume.  
   - **Bengaluru** (`10,070` orders, **−₹1.77/order**) and **Mumbai** (`8,973`, **−₹9.41/order**) are near break-even (`45.0` and `40.1` vs `46.6–47.9` orders/store-night needed).  
   - **Gurugram** (`5,239`, **−₹50.65/order**) and **Hyderabad** (`5,061`, **−₹52.14/order**) carry **84%** of the total night loss (`−₹529.3K` of `−₹631.5K`).

3. **Core night demand and reliability are strong enough to justify a focused model.**  
   Night repeat rate is **85.72%** (`7,687 / 8,968` customers averaging `3.27` night orders in 8 weeks), and night on-time delivery is **80.31%** (vs **66.58%** during the day, albeit on a 15-min vs 10-min promise). Restoring the ₹25 delivery fee immediately adds ~`₹13.42/order` to blended night net revenue (`₹11.58 → ₹25.00`), cutting the Bengaluru and Mumbai gap to **zero** and putting total night CM solidly **above break-even** once Gurugram/Hyderabad store-nights are halved.

---

## Key Risks & Mitigations

| Risk | Why It Matters | Mitigation |
|---|---|---|
| **Churn from removing free delivery** | Heavy repeat users (`3.47` orders/converter in FD) may dip briefly when the ₹25 fee returns. | Monitor Week 17–20 retention vs `control`; test a **minimum-order waiver** (e.g., free delivery ≥ ₹600) instead of a blanket ₹0 fee. |
| **SLA degradation from store consolidation** | Halving night stores in Gurugram/Hyderabad increases rider trip distance and could hurt the `80.31%` on-time rate. | Keep the 2 highest-density stores per city active and monitor `delivered_minutes` and refund rate (already higher at night: `2.72%` vs `1.81%` day). |
| **Refund drag not in base revenue formula** | `cost_sheet.json` excludes refunds from net revenue; including refunds lowers night CM by another `−₹2.84/order` (`−₹24.36`). | Track net margin *after* refunds and audit the root cause of the **50% higher night refund rate**. |
