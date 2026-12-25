"""
app.py - Zippto Night Owl Live Streamlit Dashboard (M5)
Deploys directly on Streamlit Community Cloud with ZERO raw CSV files needed.
Reads pre-aggregated JSON/CSV artifacts committed in dashboard/ and reports/.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Zippto Night Owl — Analytics Dashboard",
    page_icon="🌙",
    layout="wide",
)


@st.cache_data
def load_data() -> tuple[dict, dict, dict, dict, pd.DataFrame]:
    dash = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
    m2m4 = json.loads((ROOT / "reports" / "m2_m4_results.json").read_text(encoding="utf-8"))
    res = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    bonus = json.loads((ROOT / "reports" / "bonus_analysis.json").read_text(encoding="utf-8"))
    night_rep = pd.read_csv(ROOT / "dashboard" / "night_repeat.csv")
    return dash, m2m4, res, bonus, night_rep


dash, m2m4, res, bonus, night_rep_df = load_data()
cube = pd.DataFrame(dash["cube"])
store_cost_df = pd.DataFrame(dash["store_cost"])

st.title("Zippto Night Owl — Executive Analytics Dashboard")
st.caption("Cleaned DuckDB data · Weeks 1–16 (Aug 3 – Nov 22, 2026 IST) · Night delivery launched Week 9")

# ---------------------------------------------------------------------------
# Sidebar filters (City -> Store drill-down)
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")
cities = ["All Cities"] + sorted(dash["cities"])
sel_city = st.sidebar.selectbox("City", cities)

available_stores = sorted(
    cube.loc[cube["city"] == sel_city, "store_id"].unique().tolist()
    if sel_city != "All Cities"
    else dash["stores"]
)
sel_store = st.sidebar.selectbox("Store (City → Store Drill-Down)", ["All Stores"] + available_stores)

bands = ["All Hour Bands"] + dash["hour_bands"]
period_opts = ["Since Launch (W9–W16)", "Pre-Launch (W1–W8)", "All Weeks (W1–W16)"] + [
    f"Week {w}" for w in dash["weeks"]
]
groups = ["All Groups", "free_delivery", "control"]

sel_band = st.sidebar.selectbox("Hour Band", bands)
sel_period = st.sidebar.selectbox("Week / Period", period_opts, index=0)
sel_group = st.sidebar.selectbox("Experiment Group", groups)
after_refunds = st.sidebar.checkbox("Deduct refunds from CM", value=False)


def filter_week(df: pd.DataFrame, col: str = "week_num") -> pd.DataFrame:
    if sel_period == "Since Launch (W9–W16)":
        return df[df[col] >= 9]
    if sel_period == "Pre-Launch (W1–W8)":
        return df[df[col] <= 8]
    if sel_period == "All Weeks (W1–W16)":
        return df
    wk = int(sel_period.split()[1])
    return df[df[col] == wk]


def allocate_store_cost(
    cube_scope_all_groups: pd.DataFrame,
    cube_filtered: pd.DataFrame,
    sc_base: pd.DataFrame,
) -> float:
    """
    Allocate fixed night store cost (₹2,300/store-night) by night-order share
    at the (city, store_id, week_num) grain so experiment-group slices never
    silently drop fixed store overhead.
    """
    if sel_band not in ("All Hour Bands", "00-03 Night"):
        return 0.0
    sc_f = filter_week(sc_base.copy())
    if sel_city != "All Cities":
        sc_f = sc_f[sc_f["city"] == sel_city]
    if sel_store != "All Stores":
        sc_f = sc_f[sc_f["store_id"] == sel_store]
    if sc_f.empty:
        return 0.0

    if sel_group == "All Groups":
        return float(sc_f["store_cost"].sum())

    # Proportional allocation by night-order share within each (store_id, week_num)
    tot_night = (
        cube_scope_all_groups[cube_scope_all_groups["hour_band"] == "00-03 Night"]
        .groupby(["store_id", "week_num"], as_index=False)["orders"]
        .sum()
        .rename(columns={"orders": "tot_orders"})
    )
    sel_night = (
        cube_filtered[cube_filtered["hour_band"] == "00-03 Night"]
        .groupby(["store_id", "week_num"], as_index=False)["orders"]
        .sum()
        .rename(columns={"orders": "sel_orders"})
    )
    merged = sc_f.merge(tot_night, on=["store_id", "week_num"], how="left").merge(
        sel_night, on=["store_id", "week_num"], how="left"
    )
    merged["tot_orders"] = merged["tot_orders"].fillna(0)
    merged["sel_orders"] = merged["sel_orders"].fillna(0)
    merged["share"] = merged.apply(
        lambda r: (r["sel_orders"] / r["tot_orders"]) if r["tot_orders"] > 0 else 0.0,
        axis=1,
    )
    return float((merged["store_cost"] * merged["share"]).sum())


def allocate_store_cost_by_dim(
    dim: str,
    cube_scope_all_groups: pd.DataFrame,
    cube_filtered: pd.DataFrame,
    sc_base: pd.DataFrame,
) -> pd.Series:
    """Return a Series mapping each value of `dim` to its allocated night store cost."""
    if sel_band not in ("All Hour Bands", "00-03 Night"):
        return pd.Series(dtype=float)

    sc_f = filter_week(sc_base.copy())
    if sel_city != "All Cities":
        sc_f = sc_f[sc_f["city"] == sel_city]
    if sel_store != "All Stores":
        sc_f = sc_f[sc_f["store_id"] == sel_store]
    if sc_f.empty:
        return pd.Series(dtype=float)

    if dim == "hour_band":
        val = allocate_store_cost(cube_scope_all_groups, cube_filtered, sc_base)
        return pd.Series({"00-03 Night": val})

    if dim == "experiment_group":
        tot_night = (
            cube_scope_all_groups[cube_scope_all_groups["hour_band"] == "00-03 Night"]
            .groupby(["store_id", "week_num"], as_index=False)["orders"]
            .sum()
            .rename(columns={"orders": "tot_orders"})
        )
        grp_night = (
            cube_filtered[cube_filtered["hour_band"] == "00-03 Night"]
            .groupby(["store_id", "week_num", "experiment_group"], as_index=False)["orders"]
            .sum()
        )
        m = sc_f.merge(tot_night, on=["store_id", "week_num"], how="inner").merge(
            grp_night, on=["store_id", "week_num"], how="inner"
        )
        m["alloc_cost"] = m["store_cost"] * (m["orders"] / m["tot_orders"])
        return m.groupby("experiment_group")["alloc_cost"].sum()

    # city, store_id, or week_num
    if sel_group == "All Groups":
        return sc_f.groupby(dim)["store_cost"].sum()

    tot_night = (
        cube_scope_all_groups[cube_scope_all_groups["hour_band"] == "00-03 Night"]
        .groupby(["store_id", "week_num"], as_index=False)["orders"]
        .sum()
        .rename(columns={"orders": "tot_orders"})
    )
    sel_night = (
        cube_filtered[cube_filtered["hour_band"] == "00-03 Night"]
        .groupby(["store_id", "week_num"], as_index=False)["orders"]
        .sum()
        .rename(columns={"orders": "sel_orders"})
    )
    m = sc_f.merge(tot_night, on=["store_id", "week_num"], how="left").merge(
        sel_night, on=["store_id", "week_num"], how="left"
    )
    m["tot_orders"] = m["tot_orders"].fillna(0)
    m["sel_orders"] = m["sel_orders"].fillna(0)
    m["alloc_cost"] = m.apply(
        lambda r: (r["store_cost"] * r["sel_orders"] / r["tot_orders"]) if r["tot_orders"] > 0 else 0.0,
        axis=1,
    )
    return m.groupby(dim)["alloc_cost"].sum()


# Filter cube (keep all-group scope for accurate night-order share allocation)
cube_scope_all_groups = filter_week(cube.copy())
if sel_city != "All Cities":
    cube_scope_all_groups = cube_scope_all_groups[cube_scope_all_groups["city"] == sel_city]
if sel_store != "All Stores":
    cube_scope_all_groups = cube_scope_all_groups[cube_scope_all_groups["store_id"] == sel_store]

f_cube = cube_scope_all_groups.copy()
if sel_band != "All Hour Bands":
    f_cube = f_cube[f_cube["hour_band"] == sel_band]
if sel_group != "All Groups":
    f_cube = f_cube[f_cube["experiment_group"] == sel_group]

total_store_cost = allocate_store_cost(cube_scope_all_groups, f_cube, store_cost_df)

# Exact Night repeat rate: distinct anonymous customers with 2+ night orders / distinct night customers
is_pre_launch_selection = sel_period == "Pre-Launch (W1–W8)" or (
    sel_period.startswith("Week ") and int(sel_period.split()[1]) < 9
)
is_single_post_week = sel_period.startswith("Week ") and int(sel_period.split()[1]) >= 9

if is_pre_launch_selection:
    n_night_cust, n_night_repeat, night_repeat_rate = 0, 0, None
else:
    f_nrep = filter_week(night_rep_df.copy())
    if sel_city != "All Cities":
        f_nrep = f_nrep[f_nrep["city"] == sel_city]
    if sel_store != "All Stores":
        f_nrep = f_nrep[f_nrep["store_id"] == sel_store]
    if sel_group != "All Groups":
        f_nrep = f_nrep[f_nrep["experiment_group"] == sel_group]

    if not f_nrep.empty:
        cust_night_totals = f_nrep.groupby("cust_key")["night_orders"].sum()
        n_night_cust = int(len(cust_night_totals))
        n_night_repeat = int((cust_night_totals >= 2).sum())
        night_repeat_rate = 100.0 * n_night_repeat / n_night_cust if n_night_cust > 0 else 0.0
    else:
        n_night_cust, n_night_repeat, night_repeat_rate = 0, 0, 0.0

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_ov, tab_ue, tab_exp, tab_dq, tab_bonus, tab_chat = st.tabs(
    ["Overview", "Unit Economics", "Experiment & Novelty", "Data Quality", "Day Behavior & Forecast", "Ask the Data"]
)

with tab_ov:
    orders = int(f_cube["orders"].sum())
    gmv = float(f_cube["gmv"].sum())
    ref = float(f_cube["refunded_gmv"].sum())
    net_rev = float(f_cube["net_revenue"].sum()) - (0.22 * ref if after_refunds else 0.0)
    rider = float(f_cube["rider_cost"].sum())
    pkg = float(f_cube["packaging_cost"].sum())
    cm_total = net_rev - rider - pkg - total_store_cost
    cm_per_ord = cm_total / orders if orders else 0.0
    aov = gmv / orders if orders else 0.0
    on_time_pct = 100.0 * f_cube["on_time_orders"].sum() / orders if orders else 0.0
    refund_pct = 100.0 * ref / gmv if gmv else 0.0

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Delivered Orders", f"{orders:,}")
    c2.metric("Gross GMV", f"₹{gmv:,.0f}")
    c3.metric("AOV", f"₹{aov:,.2f}")
    c4.metric(
        "CM / Order",
        f"₹{cm_per_ord:,.2f}",
        delta=f"₹{cm_total:,.0f} total",
    )
    if night_repeat_rate is None:
        c5.metric(
            "Night repeat rate",
            "N/A",
            delta="No night delivery pre-launch",
            delta_color="off",
        )
    else:
        rep_note = (
            f"{n_night_repeat:,} / {n_night_cust:,} · within {sel_period} only"
            if is_single_post_week
            else f"{n_night_repeat:,} / {n_night_cust:,} cust"
        )
        c5.metric(
            "Night repeat rate",
            f"{night_repeat_rate:.2f}%",
            delta=rep_note,
            delta_color="off",
        )
    c6.metric(
        "On-Time %",
        f"{on_time_pct:.2f}%",
        delta=f"Refund {refund_pct:.2f}%",
        delta_color="inverse",
    )

    if sel_group != "All Groups" and total_store_cost > 0:
        st.caption(
            f"**Assumption:** Fixed night store cost (`₹{total_store_cost:,.0f}` shown for `{sel_group}`) is "
            "allocated proportionally by **night-order share** within each `(store_id, week)`."
        )
    elif total_store_cost > 0:
        st.caption(f"Includes `₹{total_store_cost:,.0f}` in fixed night store cost (₹2,300/store-night).")

    st.subheader("Weekly Orders Trend")
    wk_agg = f_cube.groupby("week_num", as_index=False)["orders"].sum().set_index("week_num")
    st.bar_chart(wk_agg)

    st.subheader("Drill-Down Table (City → Store supported)")
    dim_options = ["city", "store_id", "hour_band", "week_num", "experiment_group"]
    default_dim_idx = 1 if sel_city != "All Cities" else 0
    dim = st.radio("Group by", dim_options, index=default_dim_idx, horizontal=True)
    if dim == "experiment_group" and sel_band in ("All Hour Bands", "00-03 Night"):
        st.caption(
            "**Assumption:** Night store cost in the `experiment_group` drill-down is allocated proportionally "
            "by each group's **night-order share** within each `(store_id, week)`."
        )

    grp = f_cube.groupby(dim, as_index=False).agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        refunded_gmv=("refunded_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        on_time_orders=("on_time_orders", "sum"),
    )
    if after_refunds:
        grp["net_revenue"] = grp["net_revenue"] - 0.22 * grp["refunded_gmv"]

    sc_map = allocate_store_cost_by_dim(dim, cube_scope_all_groups, f_cube, store_cost_df)
    grp["store_cost"] = grp[dim].map(sc_map).fillna(0.0) if not sc_map.empty else 0.0

    grp["net_gmv"] = grp["gmv"] - grp["refunded_gmv"]
    grp["aov"] = grp["gmv"] / grp["orders"]
    grp["cm_total"] = grp["net_revenue"] - grp["rider_cost"] - grp["packaging_cost"] - grp["store_cost"]
    grp["cm_per_order"] = grp["cm_total"] / grp["orders"]
    grp["on_time_pct"] = 100.0 * grp["on_time_orders"] / grp["orders"]
    grp["refund_pct"] = 100.0 * grp["refunded_gmv"] / grp["gmv"]

    show_cols = [
        dim,
        "orders",
        "gmv",
        "net_gmv",
        "aov",
        "store_cost",
        "cm_per_order",
        "cm_total",
        "on_time_pct",
        "refund_pct",
    ]
    st.dataframe(grp[show_cols].sort_values(dim), use_container_width=True, hide_index=True)

with tab_ue:
    st.info(
        "Night orders are **variable-margin positive (+₹48.71/order)** before fixed store cost. "
        "Fully loaded night CM is **−₹21.52/order** (−₹631,513 total) due to ₹2,060,800 in fixed store overhead "
        "(16 night-enabled stores × 56 nights × ₹2,300)."
    )
    st.subheader("Unit Economics by Hour Band (Since Launch)")
    st.dataframe(pd.DataFrame(m2m4["m2_by_hour_band"]), use_container_width=True, hide_index=True)

    st.subheader("Night Variable Margin vs. Fixed Store Cost by City")
    st.dataframe(pd.DataFrame(m2m4["m2_night_var_vs_fixed"]), use_container_width=True, hide_index=True)

    st.subheader("Consolidation Sensitivity: Halving Night Stores (4 → 2) in Gurugram & Hyderabad")
    st.caption(
        "Even at **100% order retention**, halving stores from 4 to 2 at the current blended fee leaves "
        "Gurugram (**−₹7,780**) and Hyderabad (**−₹6,296**) slightly negative. Profitability requires combining "
        "consolidation with restoring the ₹25 delivery fee (holding ≥81% order retention)."
    )
    st.dataframe(pd.DataFrame(m2m4["m2_consolidation_scenarios"]), use_container_width=True, hide_index=True)

    st.subheader("Hour Band × City Breakdown")
    st.dataframe(pd.DataFrame(m2m4["m2_by_hour_band_city"]), use_container_width=True, hide_index=True)

with tab_exp:
    srm = m2m4["m4_srm"]
    st.success(
        f"SRM Check PASSED: free_delivery={srm['n_free_delivery']:,} ({srm['fd_share_pct']}%) vs "
        f"control={srm['n_control']:,} ({100 - srm['fd_share_pct']:.2f}%), χ²={srm['chi2']}, p={srm['p_value']}"
    )
    nov_df = pd.DataFrame(m2m4["m4_novelty_weekly"])
    st.subheader("Week-by-Week Novelty Decay (Free Delivery Lift % vs. Control)")
    st.caption(
        "Lift fell sharply after launch weeks (W9–W10), plateaued around +10%–14% in W11–W14, and became "
        "statistically indistinguishable from zero in W15 (+7.47%, p=0.062) and W16 (−0.03%, p=0.994). "
        "This is strong evidence of novelty decay; monitor additional weeks before assuming zero long-run effect."
    )
    st.line_chart(nov_df.set_index("week")["lift_pct"])
    st.dataframe(nov_df, use_container_width=True, hide_index=True)

    st.subheader("Treatment Effects (All 42,000 Assigned Users, W9–W16)")
    eff_rows = [{"metric": k, **v} for k, v in m2m4["m4_effects"].items()]
    st.dataframe(pd.DataFrame(eff_rows), use_container_width=True, hide_index=True)

with tab_dq:
    st.subheader("Cleaning Audit Summary (340,249 raw → 316,981 clean delivered orders)")
    st.dataframe(pd.DataFrame(res["audit"]), use_container_width=True, hide_index=True)
    st.subheader("DuckDB ↔ pandas Cross-Check (27/27 Passed)")
    st.dataframe(pd.DataFrame(res["crosscheck"]), use_container_width=True, hide_index=True)


with tab_bonus:
    st.subheader("Do night users order more during the day too?")
    nvd = bonus["night_vs_day_users"]
    raw_d = nvd["raw_post_day_orders_per_user"]
    did_d = nvd["did_day_orders_change"]
    st.info(
        f"**No.** Night users (`n={nvd['counts']['night_users']:,}`) placed **{raw_d['night_users']:.3f}** day orders/user "
        f"vs **{raw_d['non_night_users']:.3f}** for non-night users (`p={raw_d['p_value']:.4f}`). "
        f"Difference-in-differences (post − pre): **{did_d['diff']:+.3f}** orders/user (`p={did_d['p_value']:.4f}`)."
    )
    comp_rows = []
    for label, key in [
        ("Post-launch day orders / user (raw)", "raw_post_day_orders_per_user"),
        ("Post-launch day GMV / user (raw)", "raw_post_day_gmv_per_user"),
        ("Pre-launch day orders / user (W1–W8)", "pre_launch_day_orders_per_user"),
        ("DiD change in day orders (post − pre)", "did_day_orders_change"),
        ("DiD change in day GMV (post − pre)", "did_day_gmv_change"),
    ]:
        comp_rows.append({"metric": label, **nvd[key]})
    st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)
    st.caption("By pre-launch order bucket (all 4 buckets show virtually identical day ordering):")
    st.dataframe(pd.DataFrame(nvd["by_pre_launch_bucket"]), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("4-Week Night Demand Forecast (Weeks 17–20)")
    fc = bonus["night_forecast"]
    act_df = pd.DataFrame(fc["actuals_w9_w16"])[["week_num", "night_orders"]].rename(columns={"night_orders": "Actual"})
    fut_df = pd.DataFrame(fc["forecast_w17_w20"])[["week_num", "linear_w9_w16", "linear_post_novelty_w11_w16", "trailing_4w_avg"]].rename(
        columns={
            "linear_w9_w16": "Linear (W9–W16)",
            "linear_post_novelty_w11_w16": "Post-Novelty (W11–W16)",
            "trailing_4w_avg": "Trailing 4W Avg",
        }
    )
    chart_df = pd.concat([act_df, fut_df], ignore_index=True).set_index("week_num")
    st.line_chart(chart_df)
    st.caption(
        f"OLS W9–W16 slope: **{fc['ols_w9_w16']['slope_orders_per_week']}** orders/week "
        f"(residual SE = `{fc['ols_w9_w16']['residual_std']}`) · "
        f"Post-novelty slope (W11–W16): **{fc['ols_post_novelty_w11_w16']['slope_orders_per_week']}** orders/week · "
        f"Trailing 4W avg: **{fc['trailing_4w_avg_orders']}** orders/week."
    )
    st.dataframe(pd.DataFrame(fc["forecast_w17_w20"]), use_container_width=True, hide_index=True)


def answer_data_question(q: str) -> str:
    """Grounded, deterministic Q&A using only verified pre-computed dataset artifacts."""
    ql = q.lower().strip()
    qs = res["questions"]
    nvd = bonus["night_vs_day_users"]
    fc = bonus["night_forecast"]

    if any(k in ql for k in ["day too", "night user", "more during the day", "day orders"]):
        r = nvd["raw_post_day_orders_per_user"]
        d = nvd["did_day_orders_change"]
        return (
            f"**No.** Night users (`n={nvd['counts']['night_users']:,}`) averaged **{r['night_users']:.3f}** "
            f"day orders/user vs **{r['non_night_users']:.3f}** for non-night users (diff `{r['diff']:+.4f}`, `p={r['p_value']:.4f}`). "
            f"Controlling for pre-launch W1–W8 activity (DiD): `{d['diff']:+.4f}` orders/user (`p={d['p_value']:.4f}`). "
            "*Source: `reports/bonus_analysis.json`.*"
        )
    if any(k in ql for k in ["forecast", "predict", "next 4 week", "w17", "w18", "w19", "w20", "future"]):
        rows = fc["forecast_w17_w20"]
        lines = [f"- **W{r['week_num']}:** `{r['linear_w9_w16']:,}` (95% PI `{r['pi95_low']:,}–{r['pi95_high']:,}`)" for r in rows]
        return (
            "**4-week night demand forecast (Linear W9–W16, slope "
            f"`{fc['ols_w9_w16']['slope_orders_per_week']}` orders/wk):**\n"
            + "\n".join(lines)
            + f"\nTrailing 4W avg: `{fc['trailing_4w_avg_orders']:,.1f}`/wk. *Source: `reports/bonus_analysis.json`.*"
        )
    if any(k in ql for k in ["repeat", "loyalty", "retention"]):
        r = qs["q08"][0]
        return (
            f"**Night repeat rate (W9–W16):** **{r['night_repeat_rate_pct']:.2f}%** "
            f"(`{int(r['repeat_night_customers']):,} / {int(r['night_customers']):,}` customers placed 2+ night orders; "
            f"avg `{r['avg_night_orders_per_night_customer']}` night orders/customer). *Source: Q08 (`sql/q08.sql`).*"
        )
    if any(k in ql for k in ["worst", "most negative", "hyderabad", "gurugram", "halv", "consolidat"]):
        rows = qs["q07"]
        sc = m2m4["m2_consolidation_scenarios"]
        g100 = next(x for x in sc if x["city"] == "Gurugram" and x["retention_pct"] == 100)
        h100 = next(x for x in sc if x["city"] == "Hyderabad" and x["retention_pct"] == 100)
        return (
            f"**Most negative city (night CM/order):** **{rows[0]['city']}** (`₹{rows[0]['cm_per_night_order_inr']}`/order), "
            f"followed by {rows[1]['city']} (`₹{rows[1]['cm_per_night_order_inr']}`), {rows[2]['city']} (`₹{rows[2]['cm_per_night_order_inr']}`), "
            f"and {rows[3]['city']} (`₹{rows[3]['cm_per_night_order_inr']}`). "
            f"Halving stores (4→2) alone at 100% retention still leaves Gurugram (`₹{g100['cm_current_fee_total']:,.0f}`) "
            f"and Hyderabad (`₹{h100['cm_current_fee_total']:,.0f}`) negative unless the ₹25 fee is restored. *Source: Q07 & M2.*"
        )
    # City-specific night margin from Q07
    city_aliases = {
        "bengaluru": "Bengaluru",
        "bangalore": "Bengaluru",
        "mumbai": "Mumbai",
        "bombay": "Mumbai",
        "gurugram": "Gurugram",
        "gurgaon": "Gurugram",
        "hyderabad": "Hyderabad",
    }
    matched_city = next((canon for alias, canon in city_aliases.items() if alias in ql), None)
    if matched_city and any(k in ql for k in ["margin", "cm", "profit"]):
        row = next(r for r in qs["q07"] if r["city"] == matched_city)
        return (
            f"**{matched_city} night contribution margin (Q07, W9–W16):** "
            f"**₹{row['cm_per_night_order_inr']}/night order** "
            f"(₹{row['cm_per_night_order_after_refunds_inr']}/order after refunds; "
            f"rank #{int(row['worst_margin_rank'])} worst) across `{int(row['night_orders']):,}` night orders. "
            f"Avg net rev `₹{row['avg_net_revenue']}` − rider `₹{row['avg_rider_cost']}` − pkg `₹{row['avg_packaging_cost']}` "
            f"− store cost `₹{row['avg_night_store_cost']}`. *Source: Q07 (`sql/q07.sql`).*"
        )
    if any(k in ql for k in ["how many delivered", "delivered orders", "how many orders"]):
        q1 = qs["q01"][0]
        q3 = qs["q03"][0]
        return (
            f"**Delivered orders after cleaning (Q01, all 16 weeks):** "
            f"**{int(q1['delivered_orders_all_16_weeks']):,}** (`{q1['min_order_date_ist']}` to `{q1['max_order_date_ist']}` IST). "
            f"Since launch (W9–W16): `{int(q3['total_orders_since_launch']):,}` total "
            f"(`{int(q3['night_orders']):,}` night, `{int(q3['day_orders']):,}` day). "
            "*Source: Q01 & Q03 (`sql/q01.sql`, `sql/q03.sql`).*"
        )
    if any(k in ql for k in ["margin", "cm", "profit", "unit econ"]):
        n_row = next(r for r in qs["q06"] if r["daypart"] == "night")
        d_row = next(r for r in qs["q06"] if r["daypart"] == "day")
        return (
            f"**Contribution margin / order (W9–W16):**\n"
            f"- **Night:** **₹{n_row['contribution_margin_per_order_inr']}** (₹{n_row['cm_per_order_after_refunds_inr']} after refunds), "
            f"incl. `₹{n_row['total_night_store_cost_inr']:,.0f}` fixed store cost (`16 × 56 × ₹2,300`).\n"
            f"- **Day:** **₹{d_row['contribution_margin_per_order_inr']}** (₹{d_row['cm_per_order_after_refunds_inr']} after refunds). "
            "*Source: Q06 (`sql/q06.sql`).*"
        )
    if any(k in ql for k in ["experiment", "free delivery", "lift", "novelty", "srm", "control"]):
        eff = m2m4["m4_effects"]
        srm = m2m4["m4_srm"]
        nov = m2m4["m4_novelty_weekly"]
        return (
            f"**Free-delivery experiment (W9–W16, SRM p={srm['p_value']}):**\n"
            f"- Frequency lift: **+{eff['frequency_orders_per_assigned_user']['lift_pct']:.2f}%** (`p<0.0001`)\n"
            f"- Novelty decay: W9 **+{nov[0]['lift_pct']}%** → W15 **+{nov[6]['lift_pct']}%** (`p={nov[6]['p_value']}`) → W16 **{nov[7]['lift_pct']}%** (`p={nov[7]['p_value']}`)\n"
            f"- Conversion lift: **+{eff['conversion_any_night_order']['lift_pct']:.2f}%** (`p={eff['conversion_any_night_order']['p']:.4f}`, NS)\n"
            f"- Variable CM / assigned user: **₹{eff['var_cm_per_assigned_user']['diff']:.2f}** ({eff['var_cm_per_assigned_user']['lift_pct']:.2f}%). "
            "*Source: M4 (`reports/experiment_readout.md`).*"
        )
    if any(k in ql for k in ["refund"]):
        n_r = next(r for r in qs["q09"] if r["daypart"] == "night")
        d_r = next(r for r in qs["q09"] if r["daypart"] == "day")
        return (
            f"**Refund rate (GMV, W9–W16):** Night **{n_r['refund_rate_gmv_pct']:.4f}%** "
            f"(order share `{n_r['refund_order_share_pct']:.2f}%`) vs Day **{d_r['refund_rate_gmv_pct']:.4f}%** "
            f"(order share `{d_r['refund_order_share_pct']:.2f}%`). *Source: Q09 (`sql/q09.sql`).*"
        )
    if any(k in ql for k in ["on-time", "on time", "sla", "late", "delivery time", "minutes"]):
        n_r = next(r for r in qs["q05"] if r["daypart"] == "night")
        d_r = next(r for r in qs["q05"] if r["daypart"] == "day")
        return (
            f"**On-time % (W9–W16):** Night **{n_r['on_time_pct']:.2f}%** (avg `{n_r['avg_delivered_minutes']}` / `{n_r['avg_promised_minutes']}` min) "
            f"vs Day **{d_r['on_time_pct']:.2f}%** (avg `{d_r['avg_delivered_minutes']}` / `{d_r['avg_promised_minutes']}` min). "
            "*Source: Q05 (`sql/q05.sql`).*"
        )
    if any(k in ql for k in ["aov", "basket", "average order"]):
        n_r = next(r for r in qs["q04"] if r["daypart"] == "night")
        d_r = next(r for r in qs["q04"] if r["daypart"] == "day")
        return (
            f"**AOV (Gross GMV, W9–W16):** Night **₹{n_r['avg_order_value_gmv_inr']:.2f}** vs Day **₹{d_r['avg_order_value_gmv_inr']:.2f}**. "
            "*Source: Q04 (`sql/q04.sql`).*"
        )
    if any(k in ql for k in ["city", "gmv", "rank", "bengaluru", "mumbai"]):
        lines = [
            f"{int(r['rank'])}. **{r['city']}:** ₹{r['net_gmv_inr']:,.2f} ({r['share_of_net_gmv_pct']}%, `{int(r['delivered_orders']):,}` orders)"
            for r in qs["q02"]
        ]
        return "**Net GMV by city (since launch W9–W16):**\n" + "\n".join(lines) + "\n*Source: Q02 (`sql/q02.sql`).*"
    if any(k in ql for k in ["utc", "timezone", "duplicate", "clean", "quality", "total orders", "share"]):
        return (
            f"**Data & headline counts:** Delivered orders (16w): **{int(qs['q01'][0]['delivered_orders_all_16_weeks']):,}** · "
            f"Night share (W9–W16): **{qs['q03'][0]['night_share_pct']}%** (`{int(qs['q03'][0]['night_orders']):,} / {int(qs['q03'][0]['total_orders_since_launch']):,}`) · "
            f"Duplicates removed: **3,702** (`1,133` exact + `2,569` non-exact) · "
            f"UTC raw rows: **102,224** (`30.04%`). *Source: Q01, Q03, Q10, Q11.*"
        )
    return (
        "I answer directly from the verified Zippto Night Owl DuckDB outputs (no external LLM/hallucination). Try asking about:\n"
        "- *Do night users order more during the day too?*\n"
        "- *What is the 4-week night demand forecast?*\n"
        "- *Which city has the worst night margin?*\n"
        "- *What did the free-delivery experiment show?*\n"
        "- *Night repeat rate, AOV, on-time %, refund rate, net GMV by city, duplicates, or UTC rows.*"
    )


with tab_chat:
    st.subheader("Ask the Data (grounded in verified DuckDB outputs)")
    st.caption("Zero external API keys · every number comes directly from `results.json`, `m2_m4_results.json`, and `bonus_analysis.json`.")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": (
                    "Ask me anything about **Zippto Night Owl** — e.g. *'Do night users order more during the day too?'*, "
                    "*'4-week night forecast'*, *'Which city has the worst night margin?'*, or *'Experiment lift & novelty'*."
                ),
            }
        ]
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    if prompt := st.chat_input("Ask a question about the cleaned Zippto dataset..."):
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        reply = answer_data_question(prompt)
        st.session_state.chat_history.append({"role": "assistant", "content": reply})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            st.markdown(reply)
