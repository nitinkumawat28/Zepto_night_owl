"""
build_m2_m4_m5.py - Generates M2 (unit economics by hour band & city),
M4 (experiment readout with SRM, balance checks, CIs, p-values, novelty check),
and pre-aggregated JSON data for the M5 interactive HTML dashboard.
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
DASH_DIR = ROOT / "dashboard"


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def p_from_z(z: float) -> float:
    return 2.0 * (1.0 - norm_cdf(abs(z)))


def welch_test(a, b) -> dict:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    na, nb = len(a), len(b)
    ma, mb = float(a.mean()), float(b.mean())
    va, vb = float(a.var(ddof=1)), float(b.var(ddof=1))
    se = math.sqrt(va / na + vb / nb)
    diff = ma - mb
    z = diff / se if se > 0 else 0.0
    p = p_from_z(z)
    ci_lo, ci_hi = diff - 1.96 * se, diff + 1.96 * se
    lift = 100.0 * diff / mb if mb != 0 else float("nan")
    return {
        "treat": ma,
        "ctrl": mb,
        "diff": diff,
        "lift_pct": lift,
        "se": se,
        "ci_lo": ci_lo,
        "ci_hi": ci_hi,
        "z": z,
        "p": p,
    }


def prop_test(k1: int, n1: int, k2: int, n2: int) -> dict:
    p1, p2 = k1 / n1, k2 / n2
    diff = p1 - p2
    se_unpooled = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    p_pool = (k1 + k2) / (n1 + n2)
    se_pooled = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    z = diff / se_pooled if se_pooled > 0 else 0.0
    p = p_from_z(z)
    ci_lo, ci_hi = diff - 1.96 * se_unpooled, diff + 1.96 * se_unpooled
    lift = 100.0 * diff / p2 if p2 != 0 else float("nan")
    return {
        "treat": p1,
        "ctrl": p2,
        "diff": diff,
        "lift_pct": lift,
        "se": se_unpooled,
        "ci_lo": ci_lo,
        "ci_hi": ci_hi,
        "z": z,
        "p": p,
    }


def main() -> None:
    REPORTS_DIR.mkdir(exist_ok=True)
    DASH_DIR.mkdir(exist_ok=True)

    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        # ------------------------------------------------------------------
        # M2: Unit economics by hour band and city (since launch)
        # ------------------------------------------------------------------
        m2_band = con.execute(
            """
            WITH base AS (
                SELECT
                    *,
                    CASE
                        WHEN order_hour_ist BETWEEN 0 AND 3 THEN '00-03 Night'
                        WHEN order_hour_ist BETWEEN 4 AND 5 THEN '04-05 Early AM'
                        WHEN order_hour_ist BETWEEN 6 AND 21 THEN '06-21 Core Day'
                        ELSE '22-23 Late Eve'
                    END AS hour_band
                FROM clean_delivered_orders
                WHERE is_since_launch = TRUE
            ),
            store_cost_band AS (
                SELECT '00-03 Night' AS hour_band, SUM(night_store_cost_inr) AS store_cost
                FROM night_store_nights
            ),
            agg AS (
                SELECT
                    hour_band,
                    COUNT(*) AS orders,
                    SUM(gmv) AS gmv,
                    SUM(discount) AS discount,
                    SUM(delivery_fee) AS delivery_fee,
                    SUM(net_revenue) AS net_revenue,
                    SUM(net_revenue_after_refunds) AS net_revenue_after_refunds,
                    SUM(rider_cost) AS rider_cost,
                    SUM(packaging_cost) AS packaging_cost
                FROM base
                GROUP BY hour_band
            )
            SELECT
                a.hour_band,
                a.orders,
                ROUND(a.gmv / a.orders, 2) AS avg_gmv,
                ROUND(a.discount / a.orders, 2) AS avg_discount,
                ROUND(a.delivery_fee / a.orders, 2) AS avg_delivery_fee,
                ROUND(a.net_revenue / a.orders, 2) AS avg_net_rev,
                ROUND(a.rider_cost / a.orders, 2) AS avg_rider,
                ROUND(a.packaging_cost / a.orders, 2) AS avg_pkg,
                ROUND(COALESCE(s.store_cost, 0) / a.orders, 2) AS avg_store_cost,
                ROUND((a.net_revenue - a.rider_cost - a.packaging_cost - COALESCE(s.store_cost, 0)) / a.orders, 2) AS cm_per_order,
                ROUND((a.net_revenue_after_refunds - a.rider_cost - a.packaging_cost - COALESCE(s.store_cost, 0)) / a.orders, 2) AS cm_after_ref_per_order,
                ROUND((a.net_revenue - a.rider_cost - a.packaging_cost - COALESCE(s.store_cost, 0)), 2) AS total_cm
            FROM agg a
            LEFT JOIN store_cost_band s USING (hour_band)
            ORDER BY a.hour_band
            """
        ).df()

        m2_city = con.execute(
            """
            WITH base AS (
                SELECT
                    *,
                    CASE
                        WHEN order_hour_ist BETWEEN 0 AND 3 THEN '00-03 Night'
                        WHEN order_hour_ist BETWEEN 4 AND 5 THEN '04-05 Early AM'
                        WHEN order_hour_ist BETWEEN 6 AND 21 THEN '06-21 Core Day'
                        ELSE '22-23 Late Eve'
                    END AS hour_band
                FROM clean_delivered_orders
                WHERE is_since_launch = TRUE
            ),
            store_cost_city AS (
                SELECT city, '00-03 Night' AS hour_band, SUM(night_store_cost_inr) AS store_cost
                FROM night_store_nights
                GROUP BY city
            ),
            agg AS (
                SELECT
                    city,
                    hour_band,
                    COUNT(*) AS orders,
                    SUM(gmv) AS gmv,
                    SUM(discount) AS discount,
                    SUM(delivery_fee) AS delivery_fee,
                    SUM(net_revenue) AS net_revenue,
                    SUM(net_revenue_after_refunds) AS net_revenue_after_refunds,
                    SUM(rider_cost) AS rider_cost,
                    SUM(packaging_cost) AS packaging_cost
                FROM base
                GROUP BY city, hour_band
            )
            SELECT
                a.city,
                a.hour_band,
                a.orders,
                ROUND(a.gmv / a.orders, 2) AS avg_gmv,
                ROUND(a.net_revenue / a.orders, 2) AS avg_net_rev,
                ROUND(a.rider_cost / a.orders, 2) AS avg_rider,
                ROUND(a.packaging_cost / a.orders, 2) AS avg_pkg,
                ROUND(COALESCE(s.store_cost, 0) / a.orders, 2) AS avg_store_cost,
                ROUND((a.net_revenue - a.rider_cost - a.packaging_cost - COALESCE(s.store_cost, 0)) / a.orders, 2) AS cm_per_order,
                ROUND((a.net_revenue - a.rider_cost - a.packaging_cost - COALESCE(s.store_cost, 0)), 2) AS total_cm
            FROM agg a
            LEFT JOIN store_cost_city s USING (city, hour_band)
            ORDER BY a.hour_band, cm_per_order ASC
            """
        ).df()

        m2_night_var_vs_fixed = con.execute(
            """
            SELECT
                city,
                COUNT(*) AS orders,
                ROUND(SUM(net_revenue - rider_cost - packaging_cost) / COUNT(*), 2) AS var_cm_per_order,
                ROUND(SUM(net_revenue - rider_cost - packaging_cost), 2) AS total_var_cm,
                224 * 2300.0 AS fixed_store_cost,
                ROUND(SUM(net_revenue - rider_cost - packaging_cost) - 224 * 2300.0, 2) AS total_cm_incl_store
            FROM clean_delivered_orders
            WHERE is_since_launch = TRUE AND is_night = TRUE
            GROUP BY city
            ORDER BY total_cm_incl_store ASC
            """
        ).df()

        # ------------------------------------------------------------------
        # M4: Experiment Readout
        # ------------------------------------------------------------------
        users = con.execute("SELECT * FROM experiment_users_clean").df()
        pre = con.execute(
            """
            SELECT customer_id, COUNT(*) AS pre_orders, SUM(gmv) AS pre_gmv
            FROM clean_delivered_orders
            WHERE is_since_launch = FALSE
            GROUP BY customer_id
            """
        ).df()
        post_n = con.execute(
            """
            SELECT
                customer_id,
                COUNT(*) AS night_orders,
                SUM(gmv) AS night_gmv,
                SUM(delivery_fee) AS night_delivery_fee,
                SUM(net_revenue - rider_cost - packaging_cost) AS night_var_cm
            FROM clean_delivered_orders
            WHERE is_since_launch = TRUE AND is_night = TRUE
            GROUP BY customer_id
            """
        ).df()
        ord_n = con.execute(
            """
            SELECT
                o.order_id, o.customer_id, u.experiment_group, o.city,
                o.order_date_ist, o.gmv, o.discount, o.delivery_fee,
                o.net_revenue, o.rider_cost, o.packaging_cost,
                (o.net_revenue - o.rider_cost - o.packaging_cost) AS var_cm,
                FLOOR(DATEDIFF('day', DATE '2026-09-28', o.order_date_ist) / 7)::INT + 9 AS week_num
            FROM clean_delivered_orders o
            JOIN experiment_users_clean u USING (customer_id)
            WHERE o.is_since_launch = TRUE AND o.is_night = TRUE
            """
        ).df()

        # Check all-day cannibalization (did free_delivery cannibalize day orders?)
        post_d = con.execute(
            """
            SELECT customer_id, COUNT(*) AS day_orders, SUM(gmv) AS day_gmv
            FROM clean_delivered_orders
            WHERE is_since_launch = TRUE AND is_night = FALSE
            GROUP BY customer_id
            """
        ).df()

        # ------------------------------------------------------------------
        # M2 Consolidation scenarios: Gurugram & Hyderabad 4 -> 2 night stores
        # ------------------------------------------------------------------
        m2_consol_base = con.execute(
            """
            SELECT
                city,
                COUNT(*) AS orders,
                SUM(net_revenue - rider_cost - packaging_cost) AS var_cm,
                SUM(CASE WHEN delivery_fee = 0 THEN 25.0 ELSE 0.0 END) AS waived_fee_total,
                4 * 56 * 2300.0 AS fixed_4_stores,
                2 * 56 * 2300.0 AS fixed_2_stores
            FROM clean_delivered_orders
            WHERE is_since_launch = TRUE AND is_night = TRUE
            GROUP BY city
            ORDER BY city
            """
        ).df()

        # ------------------------------------------------------------------
        # M5 Dashboard pre-aggregated cube (city x store_id x hour_band x week x experiment_group)
        # Includes ALL 16 weeks (W1-W16) so users can inspect pre/post launch too.
        # ------------------------------------------------------------------
        dash_cube = con.execute(
            """
            WITH base AS (
                SELECT
                    o.order_id,
                    o.customer_id,
                    o.city,
                    o.store_id,
                    CASE
                        WHEN o.order_hour_ist BETWEEN 0 AND 3 THEN '00-03 Night'
                        WHEN o.order_hour_ist BETWEEN 4 AND 5 THEN '04-05 Early AM'
                        WHEN o.order_hour_ist BETWEEN 6 AND 21 THEN '06-21 Core Day'
                        ELSE '22-23 Late Eve'
                    END AS hour_band,
                    FLOOR(DATEDIFF('day', DATE '2026-08-03', o.order_date_ist) / 7)::INT + 1 AS week_num,
                    u.experiment_group,
                    o.gmv,
                    o.refunded_gmv,
                    o.discount,
                    o.delivery_fee,
                    o.net_revenue,
                    o.rider_cost,
                    o.packaging_cost,
                    o.is_on_time,
                    o.is_night,
                    o.is_since_launch
                FROM clean_delivered_orders o
                JOIN experiment_users_clean u USING (customer_id)
            )
            SELECT
                city,
                store_id,
                hour_band,
                week_num,
                experiment_group,
                COUNT(*) AS orders,
                ROUND(SUM(gmv), 2) AS gmv,
                ROUND(SUM(refunded_gmv), 2) AS refunded_gmv,
                ROUND(SUM(net_revenue), 2) AS net_revenue,
                ROUND(SUM(rider_cost), 2) AS rider_cost,
                ROUND(SUM(packaging_cost), 2) AS packaging_cost,
                SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS on_time_orders
            FROM base
            GROUP BY city, store_id, hour_band, week_num, experiment_group
            ORDER BY week_num, city, store_id, hour_band, experiment_group
            """
        ).df()

        # Exact anonymized night repeat customer table (city, store_id, week_num, experiment_group, cust_key, night_orders)
        # Uses anonymous sequential integer cust_key (no raw customer_id exposed in repo).
        dash_night_cust = con.execute(
            """
            SELECT
                o.city,
                o.store_id,
                FLOOR(DATEDIFF('day', DATE '2026-08-03', o.order_date_ist) / 7)::INT + 1 AS week_num,
                u.experiment_group,
                DENSE_RANK() OVER (ORDER BY o.customer_id)::INT AS cust_key,
                COUNT(*)::INT AS night_orders
            FROM clean_delivered_orders o
            JOIN experiment_users_clean u USING (customer_id)
            WHERE o.is_night = TRUE
            GROUP BY 1, 2, 3, 4, o.customer_id
            """
        ).df()

        # Night store-night cost per city x store_id x week (post-launch W9-W16)
        dash_store_cost = con.execute(
            """
            SELECT
                city,
                store_id,
                FLOOR(DATEDIFF('day', DATE '2026-08-03', night_date) / 7)::INT + 1 AS week_num,
                SUM(night_store_cost_inr) AS store_cost
            FROM night_store_nights
            GROUP BY 1, 2, 3
            ORDER BY 3, 1, 2
            """
        ).df()

    finally:
        con.close()

    # Merge user-level experiment table
    u = (
        users.merge(pre, on="customer_id", how="left")
        .merge(post_n, on="customer_id", how="left")
        .merge(post_d, on="customer_id", how="left")
    )
    for col in ["pre_orders", "pre_gmv", "night_orders", "night_gmv", "night_delivery_fee", "night_var_cm", "day_orders", "day_gmv"]:
        u[col] = u[col].fillna(0.0)
    u["converted_night"] = (u["night_orders"] > 0).astype(int)

    fd = u[u["experiment_group"] == "free_delivery"]
    ct = u[u["experiment_group"] == "control"]

    n_tot, n_fd, n_ct = len(u), len(fd), len(ct)
    exp_n = n_tot / 2.0
    chi2_srm = (n_fd - exp_n) ** 2 / exp_n + (n_ct - exp_n) ** 2 / exp_n
    p_srm = p_from_z(math.sqrt(chi2_srm))

    ctab = pd.crosstab(u["city"], u["experiment_group"])
    ctab["fd_share_pct"] = (100.0 * ctab["free_delivery"] / (ctab["free_delivery"] + ctab["control"])).round(2)
    # City chi-square test of independence
    obs = ctab[["free_delivery", "control"]].to_numpy()
    row_sums = obs.sum(axis=1, keepdims=True)
    col_sums = obs.sum(axis=0, keepdims=True)
    expected = row_sums * col_sums / obs.sum()
    chi2_city = float(((obs - expected) ** 2 / expected).sum())

    # Pre-launch balance
    pre_balance = {
        "pre_orders": welch_test(fd["pre_orders"], ct["pre_orders"]),
        "pre_gmv": welch_test(fd["pre_gmv"], ct["pre_gmv"]),
    }

    # Primary treatment effects
    effects = {
        "conversion_any_night_order": prop_test(int(fd["converted_night"].sum()), n_fd, int(ct["converted_night"].sum()), n_ct),
        "frequency_orders_per_assigned_user": welch_test(fd["night_orders"], ct["night_orders"]),
        "frequency_orders_per_converter": welch_test(
            fd.loc[fd["converted_night"] == 1, "night_orders"],
            ct.loc[ct["converted_night"] == 1, "night_orders"],
        ),
        "aov_gmv_per_night_order": welch_test(
            ord_n.loc[ord_n["experiment_group"] == "free_delivery", "gmv"],
            ord_n.loc[ord_n["experiment_group"] == "control", "gmv"],
        ),
        "delivery_fee_per_night_order": welch_test(
            ord_n.loc[ord_n["experiment_group"] == "free_delivery", "delivery_fee"],
            ord_n.loc[ord_n["experiment_group"] == "control", "delivery_fee"],
        ),
        "var_cm_per_night_order": welch_test(
            ord_n.loc[ord_n["experiment_group"] == "free_delivery", "var_cm"],
            ord_n.loc[ord_n["experiment_group"] == "control", "var_cm"],
        ),
        "var_cm_per_assigned_user": welch_test(fd["night_var_cm"], ct["night_var_cm"]),
        "day_orders_per_assigned_user_check": welch_test(fd["day_orders"], ct["day_orders"]),
    }

    # Week-by-week novelty check (Weeks 9..16)
    novelty_rows = []
    for wk in range(9, 17):
        w_df = ord_n[ord_n["week_num"] == wk]
        fd_cnt = w_df[w_df["experiment_group"] == "free_delivery"].groupby("customer_id").size()
        ct_cnt = w_df[w_df["experiment_group"] == "control"].groupby("customer_id").size()
        fd_vec = fd["customer_id"].map(fd_cnt).fillna(0.0).to_numpy()
        ct_vec = ct["customer_id"].map(ct_cnt).fillna(0.0).to_numpy()
        t = welch_test(fd_vec, ct_vec)
        novelty_rows.append(
            {
                "week": wk,
                "fd_orders_per_user": round(t["treat"], 5),
                "ctrl_orders_per_user": round(t["ctrl"], 5),
                "diff": round(t["diff"], 5),
                "lift_pct": round(t["lift_pct"], 2),
                "p_value": round(t["p"], 5),
            }
        )

    print("=== M2 BY HOUR BAND ===")
    print(m2_band.to_string(index=False))
    print("\n=== M2 BY HOUR BAND x CITY ===")
    print(m2_city.to_string(index=False))
    print("\n=== M2 NIGHT VARIABLE vs FIXED STORE COST ===")
    print(m2_night_var_vs_fixed.to_string(index=False))

    print(f"\n=== M4 SRM CHECK ===")
    print(f"free_delivery={n_fd:,} ({100*n_fd/n_tot:.2f}%), control={n_ct:,} ({100*n_ct/n_tot:.2f}%), chi2={chi2_srm:.4f}, p={p_srm:.4f}")
    print(f"City balance chi2 (df=3) = {chi2_city:.4f}")
    print(ctab.to_string())

    print("\n=== M4 PRE-LAUNCH BALANCE ===")
    for k, v in pre_balance.items():
        print(f"  {k}: fd={v['treat']:.4f}, ctrl={v['ctrl']:.4f}, diff={v['diff']:.4f}, 95%CI=[{v['ci_lo']:.4f}, {v['ci_hi']:.4f}], p={v['p']:.4f}")

    print("\n=== M4 TREATMENT EFFECTS ===")
    for k, v in effects.items():
        print(f"  {k}: fd={v['treat']:.5f}, ctrl={v['ctrl']:.5f}, diff={v['diff']:.5f}, lift={v['lift_pct']:.2f}%, 95%CI=[{v['ci_lo']:.5f}, {v['ci_hi']:.5f}], p={v['p']:.6f}")

    print("\n=== M4 NOVELTY CHECK (W9-W16) ===")
    print(pd.DataFrame(novelty_rows).to_string(index=False))

    # Consolidation scenarios (4 -> 2 stores in Gurugram & Hyderabad)
    consol_scenarios = []
    for _, r in m2_consol_base.iterrows():
        city_name = str(r["city"])
        if city_name not in ("Gurugram", "Hyderabad"):
            continue
        ords = int(r["orders"])
        var_cm = float(r["var_cm"])
        waived = float(r["waived_fee_total"])
        fixed_2 = float(r["fixed_2_stores"])
        for ret in (1.0, 0.9, 0.8):
            ret_ords = ords * ret
            cm_cur = var_cm * ret - fixed_2
            cm_fee = (var_cm + waived) * ret - fixed_2
            consol_scenarios.append({
                "city": city_name,
                "retention_pct": int(ret * 100),
                "retained_orders": round(ret_ords, 0),
                "fixed_2_store_cost": round(fixed_2, 2),
                "cm_current_fee_total": round(cm_cur, 2),
                "cm_current_fee_per_order": round(cm_cur / ret_ords, 2),
                "cm_if_25_fee_restored_total": round(cm_fee, 2),
                "cm_if_25_fee_restored_per_order": round(cm_fee / ret_ords, 2),
            })

    print("\n=== M2 CONSOLIDATION SCENARIOS (4 -> 2 NIGHT STORES) ===")
    print(pd.DataFrame(consol_scenarios).to_string(index=False))

    # Save structured outputs
    m2_m4_payload = {
        "m2_by_hour_band": m2_band.to_dict(orient="records"),
        "m2_by_hour_band_city": m2_city.to_dict(orient="records"),
        "m2_night_var_vs_fixed": m2_night_var_vs_fixed.to_dict(orient="records"),
        "m2_consolidation_scenarios": consol_scenarios,
        "m4_srm": {
            "n_total": n_tot,
            "n_free_delivery": n_fd,
            "n_control": n_ct,
            "fd_share_pct": round(100.0 * n_fd / n_tot, 2),
            "chi2": round(chi2_srm, 4),
            "p_value": round(p_srm, 4),
            "city_chi2": round(chi2_city, 4),
            "city_table": ctab.reset_index().to_dict(orient="records"),
        },
        "m4_pre_balance": pre_balance,
        "m4_effects": effects,
        "m4_novelty_weekly": novelty_rows,
    }
    (REPORTS_DIR / "m2_m4_results.json").write_text(json.dumps(m2_m4_payload, indent=2), encoding="utf-8")

    # Compact night-customer file for exact distinct-customer repeat rate in app.py & HTML dashboard
    night_cust_path = DASH_DIR / "night_repeat.csv"
    dash_night_cust.to_csv(night_cust_path, index=False)

    # Verify default post-launch night repeat rate = 85.72% (using anonymous cust_key)
    nc_post = dash_night_cust[dash_night_cust["week_num"] >= 9].groupby("cust_key")["night_orders"].sum()
    default_rep_pct = 100.0 * (nc_post >= 2).mean()
    print(f"\nVerified default night repeat rate (W9-W16): {default_rep_pct:.2f}% ({int((nc_post >= 2).sum())}/{len(nc_post)})")

    # Dashboard data payload (self-contained JSON embedded later in HTML)
    dash_payload = {
        "cube": dash_cube.to_dict(orient="records"),
        "store_cost": dash_store_cost.to_dict(orient="records"),
        "cities": sorted(dash_cube["city"].unique().tolist()),
        "stores": sorted(dash_cube["store_id"].unique().tolist()),
        "hour_bands": ["00-03 Night", "04-05 Early AM", "06-21 Core Day", "22-23 Late Eve"],
        "weeks": sorted(int(w) for w in dash_cube["week_num"].unique().tolist()),
        "groups": ["control", "free_delivery"],
    }
    (DASH_DIR / "data.json").write_text(json.dumps(dash_payload), encoding="utf-8")
    print(f"Saved {REPORTS_DIR / 'm2_m4_results.json'}, {DASH_DIR / 'data.json'}, and {night_cust_path} ({night_cust_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
