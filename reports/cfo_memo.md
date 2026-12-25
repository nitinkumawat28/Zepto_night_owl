# CFO Memo — Zippto Night Owl

**To:** Chief Financial Officer, Zippto · **From:** Senior Data Analyst · **Date:** 25 Dec 2026  
**Subject:** Night Delivery & Free-Delivery Waiver Decision (Weeks 9–16 Review)

## Decision
1. **End the blanket ₹0 night delivery fee.** It eroded **−₹12.48 per assigned user** in variable margin while showing strong novelty decay across Weeks 9–16.
2. **Keep Bengaluru & Mumbai at 4 night stores each; consolidate Gurugram & Hyderabad (4 → 2) only together with restoring the ₹25 fee** (halving stores alone still leaves both slightly negative even at 100% order retention).

## Three Pieces of Evidence
1. **Free delivery shows strong novelty decay and destroys margin.**  
   Clean 50/50 test (`42,000` users; SRM `p = 0.3389`; city & pre-launch spend balanced). No conversion lift (`21.53%` vs `21.18%`, `p = 0.377`) or AOV lift (`₹475.54` vs `₹474.54`, `p = 0.707`). Frequency lift fell from **+36.57% (W9)** and **+27.19% (W10)** to a **+10–14% plateau (W11–W14)**, turning statistically insignificant in **W15 (+7.47%, `p = 0.062`)** and flat in **W16 (−0.03%, `p = 0.994`)**. Variable CM fell **−₹24.73/night order (`−39.9%`)** and **−₹12.48/assigned user (`−31.0%`, `p < 0.0001`)**. *Note: W16 is a single flat week; continue monitoring after fee restoration.*
2. **Night orders are variable-margin positive; losses are driven by fixed-store density.**  
   Across `29,343` delivered night orders (`16.89%` of volume), net revenue (`₹113.71`) covers rider (`₹58.00`) and packaging (`₹7.00`), leaving **+₹48.71/order**. Total night CM turns negative (**−₹21.52/order**; **−₹24.36** after refunds) only due to **₹2,060,800** in fixed store cost (`16 × 56 × ₹2,300 = ₹70.23/order`). **Bengaluru** (**−₹1.77/order**) and **Mumbai** (**−₹9.41/order**) are near break-even. **Gurugram** (**−₹50.65/order**) and **Hyderabad** (**−₹52.14/order**) account for **84%** of the loss (`−₹529.3K` of `−₹631.5K`).  
   - **Consolidation reality (4 → 2 stores, fixed cost ₹257,600/city):** At the current blended fee, **even 100% order retention** leaves Gurugram (**−₹7,780**) and Hyderabad (**−₹6,296**) negative. **Pairing 4 → 2 consolidation with restoring the ₹25 fee** flips both positive at 100% retention (**+₹63.6K** / **+₹60.1K**) and 90% retention (**+₹31.5K** / **+₹28.3K**), and near break-even at 80% (**−₹0.7K** / **−₹3.5K**).
3. **Core demand and SLA performance justify a focused night model.**  
   Night repeat rate is **85.72%** (`7,687 / 8,968` customers; avg `3.27` orders in 8 weeks) and on-time delivery is **80.31%** (vs `66.58%` day on a 10-min promise vs 15-min night). Restoring ₹25 adds ~`₹13.42/order` to blended night net revenue (`₹11.58 → ₹25.00`), moving Bengaluru & Mumbai above break-even with zero store cuts if order retention holds.

## Key Risks & Mitigations
| Risk | Why It Matters | Mitigation |
|---|---|---|
| **Order loss from fee return / consolidation** | Falling below ~80–81% retention in Gurugram/Hyderabad erases the 2-store break-even even at ₹25 fee. | Track W17–W20 orders/user vs `control`; test a ₹600+ free-delivery threshold rather than blanket ₹0. |
| **SLA drop from fewer stores** | Longer rider trips could hurt the `80.31%` on-time rate. | Retain the 2 highest-density stores per city; monitor `delivered_minutes` weekly. |
| **Higher night refund drag** | Refunds are excluded from `cost_sheet.json` net revenue; night refund rate is **2.72%** vs **1.81%** day (`−₹2.84/order`). | Report CM after refunds alongside base CM and audit night refund causes. |
