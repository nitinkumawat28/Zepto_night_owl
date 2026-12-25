# Bonus Analysis — Day Behavior of Night Users & 4-Week Night Forecast

Reproducible script: [build_bonus.py](../build_bonus.py) · Data output: [bonus_analysis.json](bonus_analysis.json).

---

## 1. Do Night Users Order More During the Day Too?

**Short answer: No.** Across all 42,000 assigned users in Weeks 9–16, night users (`n = 8,968`) order during the day at essentially the **exact same rate** as non-night users (`n = 33,032`), both raw and after controlling for pre-launch baseline activity (Weeks 1–8).

| Comparison | Night Users | Non-Night Users | Diff | 95% CI | p-value |
|---|---:|---:|---:|---:|---:|
| **Post-launch day orders / user** (raw) | 3.4391 | 3.4373 | +0.0018 (+0.05%) | [−0.0694, +0.0731] | 0.9602 |
| **Post-launch day GMV / user** (raw) | ₹1,976.54 | ₹1,978.02 | −₹1.48 (−0.07%) | [−₹44.08, +₹41.12] | 0.9458 |
| **Pre-launch day orders / user** (W1–W8) | 3.4539 | 3.3991 | +0.0548 (+1.61%) | [−0.0162, +0.1258] | 0.1302 |
| **DiD change in day orders** (post − pre) | −0.0148 | +0.0382 | −0.0530 | [−0.1141, +0.0081] | 0.0889 |
| **DiD change in day GMV** (post − pre) | −₹14.53 | +₹17.15 | −₹31.69 | [−₹70.57, +₹7.20] | 0.1102 |

*(Note: Comparing night users against **only active** day-only users `n = 28,612` yields `3.44` vs `3.97` day orders/user, `p < 0.0001`, but that gap is a selection artifact from excluding zero-order users from the day-only group. Within every pre-launch order bucket — `0`, `1–2`, `3–5`, `6+` — night users and non-night users have nearly identical post-launch day orders.)*

| Pre-Launch Bucket (W1–W8) | Night Users | Non-Night Users | Diff |
|---|---:|---:|---:|
| 0 pre orders | 1.212 | 1.279 | −0.067 |
| 1–2 pre orders | 2.201 | 2.213 | −0.012 |
| 3–5 pre orders | 3.677 | 3.716 | −0.039 |
| 6+ pre orders | 6.455 | 6.518 | −0.063 |

---

## 2. Four-Week Night Demand Forecast (Weeks 17–20)

Weekly night orders moved from **3,946 (W9)** to **3,538 (W16)**:
- **OLS linear trend (W9–W16):** `−51.61` orders/week (residual SE = `88.30`).
- **Post-novelty linear trend (W11–W16):** `−32.71` orders/week.
- **Trailing 4-week average (W13–W16):** `3,570.0` orders/week.

| Forecast Week | Linear Trend (W9–W16) | 95% Prediction Interval | Post-Novelty Trend (W11–W16) | Trailing 4-Week Avg |
|---:|---:|---:|---:|---:|
| **W17** | **3,436** | 3,162 – 3,710 | 3,491 | 3,570 |
| **W18** | **3,384** | 3,091 – 3,678 | 3,458 | 3,570 |
| **W19** | **3,332** | 3,017 – 3,648 | 3,425 | 3,570 |
| **W20** | **3,281** | 2,942 – 3,620 | 3,393 | 3,570 |

**Assumptions:** Holds current pricing and store count constant. If the ₹25 delivery fee is restored or Gurugram/Hyderabad stores are consolidated (4 → 2), treat the lower half of the 95% PI (`~2,940–3,300` orders/week) as the conservative planning range.

---

## 3. Ask the Data Chat Tab (Streamlit)

Added to [app.py](../app.py) as a zero-API-key, deterministic Q&A tab grounded directly in `results.json`, `m2_m4_results.json`, and `bonus_analysis.json`. Supports natural-language questions on Q01 delivered orders, city-specific Q07 night margins (e.g., *"Mumbai margin"*), night-vs-day ordering behavior, the 4-week forecast, repeat rate, refund rate, on-time %, AOV, net GMV, experiment lift/novelty, duplicates, and UTC counts.
