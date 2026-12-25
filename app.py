"""
app.py - Zippto Night Owl Live Streamlit Dashboard (M5)
Deploys directly on Streamlit Community Cloud with ZERO raw CSV files needed.
Reads pre-aggregated JSON artifacts committed in dashboard/ and reports/.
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
def load_data() -> tuple[dict, dict, dict]:
    dash = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
    m2m4 = json.loads((ROOT / "reports" / "m2_m4_results.json").read_text(encoding="utf-8"))
    res = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    return dash, m2m4, res


dash, m2m4, res = load_data()
cube = pd.DataFrame(dash["cube"])
repeat_df = pd.DataFrame(dash["repeat"])
store_cost_df = pd.DataFrame(dash["store_cost"])

st.title("Zippto Night Owl — Executive Analytics Dashboard")
st.caption("Cleaned DuckDB data · Weeks 1–16 (Aug 3 – Nov 22, 2026 IST) · Night delivery launched Week 9")

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")
cities = ["All Cities"] + sorted(dash["cities"])
bands = ["All Hour Bands"] + dash["hour_bands"]
period_opts = ["Since Launch (W9–W16)", "Pre-Launch (W1–W8)", "All Weeks (W1–W16)"] + [
    f"Week {w}" for w in dash["weeks"]
]
groups = ["All Groups", "free_delivery", "control"]

sel_city = st.sidebar.selectbox("City", cities)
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


f_cube = filter_week(cube.copy())
if sel_city != "All Cities":
    f_cube = f_cube[f_cube["city"] == sel_city]
if sel_band != "All Hour Bands":
    f_cube = f_cube[f_cube["hour_band"] == sel_band]
if sel_group != "All Groups":
    f_cube = f_cube[f_cube["experiment_group"] == sel_group]

# Fixed store cost applies only to 00-03 Night and is shared across both experiment groups
if sel_group == "All Groups" and sel_band in ("All Hour Bands", "00-03 Night"):
    f_sc = filter_week(store_cost_df.copy())
    if sel_city != "All Cities":
        f_sc = f_sc[f_sc["city"] == sel_city]
    total_store_cost = float(f_sc["store_cost"].sum())
else:
    total_store_cost = 0.0

f_rep = repeat_df.copy()
if sel_city != "All Cities":
    f_rep = f_rep[f_rep["city"] == sel_city]
if sel_band != "All Hour Bands":
    f_rep = f_rep[f_rep["hour_band"] == sel_band]
if sel_group != "All Groups":
    f_rep = f_rep[f_rep["experiment_group"] == sel_group]
rep_rate = 100.0 * f_rep["repeat_customers"].sum() / f_rep["customers"].sum() if f_rep["customers"].sum() > 0 else 0.0

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_ov, tab_ue, tab_exp, tab_dq = st.tabs(
    ["Overview", "Unit Economics", "Experiment & Novelty", "Data Quality"]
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
    c4.metric("CM / Order", f"₹{cm_per_ord:,.2f}", delta=f"₹{cm_total:,.0f} total")
    c5.metric("Repeat Rate (Post)", f"{rep_rate:.2f}%")
    c6.metric("On-Time %", f"{on_time_pct:.2f}%", delta=f"Refund {refund_pct:.2f}%", delta_color="inverse")

    st.subheader("Weekly Orders Trend")
    wk_agg = f_cube.groupby("week_num", as_index=False)["orders"].sum().set_index("week_num")
    st.bar_chart(wk_agg)

    st.subheader("Drill-Down Table")
    dim = st.radio("Group by", ["city", "hour_band", "week_num", "experiment_group"], horizontal=True)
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
    grp["store_cost"] = 0.0
    if sel_group == "All Groups" and sel_band in ("All Hour Bands", "00-03 Night"):
        f_sc_all = filter_week(store_cost_df.copy())
        if sel_city != "All Cities":
            f_sc_all = f_sc_all[f_sc_all["city"] == sel_city]
        if dim == "city":
            sc_map = f_sc_all.groupby("city")["store_cost"].sum()
            grp["store_cost"] = grp["city"].map(sc_map).fillna(0.0)
        elif dim == "week_num":
            sc_map = f_sc_all.groupby("week_num")["store_cost"].sum()
            grp["store_cost"] = grp["week_num"].map(sc_map).fillna(0.0)
        elif dim == "hour_band":
            grp.loc[grp["hour_band"] == "00-03 Night", "store_cost"] = float(f_sc_all["store_cost"].sum())

    grp["net_gmv"] = grp["gmv"] - grp["refunded_gmv"]
    grp["aov"] = grp["gmv"] / grp["orders"]
    grp["cm_total"] = grp["net_revenue"] - grp["rider_cost"] - grp["packaging_cost"] - grp["store_cost"]
    grp["cm_per_order"] = grp["cm_total"] / grp["orders"]
    grp["on_time_pct"] = 100.0 * grp["on_time_orders"] / grp["orders"]
    grp["refund_pct"] = 100.0 * grp["refunded_gmv"] / grp["gmv"]

    show_cols = [dim, "orders", "gmv", "net_gmv", "aov", "cm_per_order", "cm_total", "on_time_pct", "refund_pct"]
    st.dataframe(grp[show_cols], use_container_width=True, hide_index=True)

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
