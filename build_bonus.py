"""
build_bonus.py - Computes:
1. Do night users order more during the day too? (raw comparison + pre-launch controlled)
2. 4-week night demand forecast (Weeks 17-20) from Weeks 9-16 actuals
Saves structured results to reports/bonus_analysis.json.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "zippto.duckdb"
REPORTS_DIR = ROOT / "reports"


def p_from_z(z: float) -> float:
    return 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(z) / math.sqrt(2.0))))


def welch(a: np.ndarray, b: np.ndarray) -> dict:
    ma, mb = float(a.mean()), float(b.mean())
    va, vb = float(a.var(ddof=1)), float(b.var(ddof=1))
    se = math.sqrt(va / len(a) + vb / len(b))
    diff = ma - mb
    z = diff / se if se > 0 else 0.0
    return {
        "night_users": round(ma, 4),
        "non_night_users": round(mb, 4),
        "diff": round(diff, 4),
        "lift_pct": round(100.0 * diff / mb, 2) if mb else 0.0,
        "ci_lo": round(diff - 1.96 * se, 4),
        "ci_hi": round(diff + 1.96 * se, 4),
        "p_value": round(p_from_z(z), 6),
    }


def main() -> None:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        user_df = con.execute(
            """
            WITH pre AS (
                SELECT
                    customer_id,
                    COUNT(*) AS pre_day_orders,
                    SUM(gmv) AS pre_day_gmv
                FROM clean_delivered_orders
                WHERE is_since_launch = FALSE
                GROUP BY customer_id
            ),
            post_day AS (
                SELECT
                    customer_id,
                    COUNT(*) AS post_day_orders,
                    SUM(gmv) AS post_day_gmv
                FROM clean_delivered_orders
                WHERE is_since_launch = TRUE AND is_night = FALSE
                GROUP BY customer_id
            ),
            post_night AS (
                SELECT
                    customer_id,
                    COUNT(*) AS post_night_orders,
                    SUM(gmv) AS post_night_gmv
                FROM clean_delivered_orders
                WHERE is_since_launch = TRUE AND is_night = TRUE
                GROUP BY customer_id
            )
            SELECT
                u.customer_id,
                u.city,
                u.experiment_group,
                COALESCE(pre.pre_day_orders, 0) AS pre_day_orders,
                COALESCE(pre.pre_day_gmv, 0.0) AS pre_day_gmv,
                COALESCE(pd.post_day_orders, 0) AS post_day_orders,
                COALESCE(pd.post_day_gmv, 0.0) AS post_day_gmv,
                COALESCE(pn.post_night_orders, 0) AS post_night_orders,
                COALESCE(pn.post_night_gmv, 0.0) AS post_night_gmv,
                (COALESCE(pn.post_night_orders, 0) > 0) AS is_night_user
            FROM experiment_users_clean u
            LEFT JOIN pre ON u.customer_id = pre.customer_id
            LEFT JOIN post_day pd ON u.customer_id = pd.customer_id
            LEFT JOIN post_night pn ON u.customer_id = pn.customer_id
            """
        ).df()

        wk_night = con.execute(
            """
            SELECT
                FLOOR(DATEDIFF('day', DATE '2026-08-03', order_date_ist) / 7)::INT + 1 AS week_num,
                COUNT(*) AS night_orders,
                ROUND(SUM(gmv), 2) AS night_gmv,
                ROUND(SUM(net_revenue - rider_cost - packaging_cost), 2) AS night_var_cm
            FROM clean_delivered_orders
            WHERE is_since_launch = TRUE AND is_night = TRUE
            GROUP BY 1
            ORDER BY 1
            """
        ).df()
    finally:
        con.close()

    # ------------------------------------------------------------------
    # 1. Do night users order more during the day too?
    # ------------------------------------------------------------------
    night_u = user_df[user_df["is_night_user"]]
    non_night_u = user_df[~user_df["is_night_user"]]
    day_only_active = user_df[(~user_df["is_night_user"]) & (user_df["post_day_orders"] > 0)]

    # Difference-in-differences style check: (post_day_orders - pre_day_orders)
    user_df["day_orders_delta"] = user_df["post_day_orders"] - user_df["pre_day_orders"]
    user_df["day_gmv_delta"] = user_df["post_day_gmv"] - user_df["pre_day_gmv"]

    nu_d = user_df[user_df["is_night_user"]]
    nnu_d = user_df[~user_df["is_night_user"]]

    # Also check correlation inside pre-active users bucketed by pre_day_orders == 0, 1-2, 3-5, 6+
    def bucket(n: float) -> str:
        if n == 0:
            return "0 pre orders"
        if n <= 2:
            return "1-2 pre orders"
        if n <= 5:
            return "3-5 pre orders"
        return "6+ pre orders"

    user_df["pre_bucket"] = user_df["pre_day_orders"].map(bucket)
    bucket_rows = []
    for b in ["0 pre orders", "1-2 pre orders", "3-5 pre orders", "6+ pre orders"]:
        sub = user_df[user_df["pre_bucket"] == b]
        sn = sub[sub["is_night_user"]]
        so = sub[~sub["is_night_user"]]
        bucket_rows.append(
            {
                "pre_bucket": b,
                "night_users_n": int(len(sn)),
                "non_night_users_n": int(len(so)),
                "night_user_post_day_orders": round(float(sn["post_day_orders"].mean()), 3),
                "non_night_user_post_day_orders": round(float(so["post_day_orders"].mean()), 3),
                "diff": round(float(sn["post_day_orders"].mean() - so["post_day_orders"].mean()), 3),
            }
        )

    day_comparison = {
        "counts": {
            "total_users": int(len(user_df)),
            "night_users": int(len(night_u)),
            "non_night_users": int(len(non_night_u)),
            "day_only_active_users": int(len(day_only_active)),
        },
        "raw_post_day_orders_per_user": welch(night_u["post_day_orders"].to_numpy(), non_night_u["post_day_orders"].to_numpy()),
        "raw_post_day_gmv_per_user": welch(night_u["post_day_gmv"].to_numpy(), non_night_u["post_day_gmv"].to_numpy()),
        "pre_launch_day_orders_per_user": welch(night_u["pre_day_orders"].to_numpy(), non_night_u["pre_day_orders"].to_numpy()),
        "pre_launch_day_gmv_per_user": welch(night_u["pre_day_gmv"].to_numpy(), non_night_u["pre_day_gmv"].to_numpy()),
        "did_day_orders_change": welch(nu_d["day_orders_delta"].to_numpy(), nnu_d["day_orders_delta"].to_numpy()),
        "did_day_gmv_change": welch(nu_d["day_gmv_delta"].to_numpy(), nnu_d["day_gmv_delta"].to_numpy()),
        "vs_day_only_active_post_day_orders": welch(night_u["post_day_orders"].to_numpy(), day_only_active["post_day_orders"].to_numpy()),
        "by_pre_launch_bucket": bucket_rows,
    }

    # ------------------------------------------------------------------
    # 2. 4-week night demand forecast (Weeks 17-20)
    # ------------------------------------------------------------------
    x = wk_night["week_num"].to_numpy(dtype=float)
    y = wk_night["night_orders"].to_numpy(dtype=float)
    # Ordinary least squares linear trend on W9-W16
    slope, intercept = np.polyfit(x, y, 1)
    fitted = slope * x + intercept
    resid = y - fitted
    s_err = float(np.sqrt(np.sum(resid**2) / (len(x) - 2)))
    x_mean = float(x.mean())
    s_xx = float(np.sum((x - x_mean) ** 2))
    # 95% prediction interval multiplier (t_0.975, df=6 ≈ 2.447)
    t_crit = 2.447

    avg_4w = float(y[-4:].mean())
    # Post-novelty trend (W11-W16 only)
    x_pn, y_pn = x[2:], y[2:]
    slope_pn, int_pn = np.polyfit(x_pn, y_pn, 1)

    forecast_rows = []
    for wk in range(17, 21):
        lin_pred = float(slope * wk + intercept)
        se_pred = s_err * math.sqrt(1.0 + 1.0 / len(x) + ((wk - x_mean) ** 2) / s_xx)
        lo_95 = lin_pred - t_crit * se_pred
        hi_95 = lin_pred + t_crit * se_pred
        pn_pred = float(slope_pn * wk + int_pn)
        forecast_rows.append(
            {
                "week_num": wk,
                "linear_w9_w16": round(lin_pred),
                "pi95_low": round(lo_95),
                "pi95_high": round(hi_95),
                "linear_post_novelty_w11_w16": round(pn_pred),
                "trailing_4w_avg": round(avg_4w),
            }
        )

    # Also compute implied night CM under the 4-week forecast (current fee vs ₹25 restored)
    avg_var_cm = float((wk_night["night_var_cm"] / wk_night["night_orders"]).mean())
    weekly_fixed_cost = 16 * 7 * 2300.0  # 257,600 / week

    forecast = {
        "actuals_w9_w16": wk_night.to_dict(orient="records"),
        "ols_w9_w16": {
            "slope_orders_per_week": round(float(slope), 2),
            "intercept": round(float(intercept), 2),
            "residual_std": round(s_err, 2),
        },
        "ols_post_novelty_w11_w16": {
            "slope_orders_per_week": round(float(slope_pn), 2),
            "intercept": round(float(int_pn), 2),
        },
        "trailing_4w_avg_orders": round(avg_4w, 1),
        "avg_var_cm_per_night_order": round(avg_var_cm, 2),
        "weekly_fixed_store_cost_16_stores": weekly_fixed_cost,
        "forecast_w17_w20": forecast_rows,
    }

    print("=== 1. DO NIGHT USERS ORDER MORE DURING THE DAY? ===")
    print(f"Night users: {len(night_u):,} | Non-night users: {len(non_night_u):,} | Day-only active: {len(day_only_active):,}")
    for k in [
        "raw_post_day_orders_per_user",
        "pre_launch_day_orders_per_user",
        "did_day_orders_change",
        "vs_day_only_active_post_day_orders",
        "raw_post_day_gmv_per_user",
        "did_day_gmv_change",
    ]:
        print(f"  {k}: {day_comparison[k]}")
    print("\nBy pre-launch order bucket:")
    print(pd.DataFrame(bucket_rows).to_string(index=False))

    print("\n=== 2. 4-WEEK NIGHT DEMAND FORECAST (W17-W20) ===")
    print("Actuals W9-W16:")
    print(wk_night.to_string(index=False))
    print(f"\nOLS W9-W16 slope: {slope:.2f} orders/week (residual SE={s_err:.2f})")
    print(f"OLS W11-W16 (post-novelty) slope: {slope_pn:.2f} orders/week")
    print(f"Trailing 4-week avg (W13-W16): {avg_4w:.1f} orders/week")
    print("\nForecast W17-W20:")
    print(pd.DataFrame(forecast_rows).to_string(index=False))

    out = {"night_vs_day_users": day_comparison, "night_forecast": forecast}
    (REPORTS_DIR / "bonus_analysis.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nSaved {REPORTS_DIR / 'bonus_analysis.json'}")


if __name__ == "__main__":
    main()
