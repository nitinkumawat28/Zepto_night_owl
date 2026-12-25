"""
run_all.py - Rebuild Zippto Night Owl analytics from raw CSV/JSON files.

1. Executes sql/01_cleaning.sql in a fresh DuckDB database (zippto.duckdb).
2. Verifies join row-counts do not multiply rows.
3. Executes sql/q01.sql .. sql/q12.sql and prints formatted results.
4. Independently recomputes all 12 answers in pandas and reports any mismatch.
5. Writes structured results to reports/results.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent
SQL_DIR = ROOT / "sql"
REPORTS_DIR = ROOT / "reports"
DB_PATH = ROOT / "zippto.duckdb"


def load_cost_sheet() -> dict:
    with open(ROOT / "cost_sheet.json", "r", encoding="utf-8") as f:
        return json.load(f)


def run_duckdb_pipeline(con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    print("Running sql/01_cleaning.sql ...")
    cleaning_sql = (SQL_DIR / "01_cleaning.sql").read_text(encoding="utf-8")
    con.execute(cleaning_sql)

    audit_df = con.execute("SELECT * FROM dq_audit").df()

    # Join-safety verification
    delivered_pre_join = con.execute(
        "SELECT COUNT(*) FROM orders_non_test WHERE status = 'DELIVERED'"
    ).fetchone()[0]
    delivered_post_join = con.execute("SELECT COUNT(*) FROM clean_delivered_orders").fetchone()[0]
    exp_pre_join = con.execute(
        "SELECT COUNT(*) FROM raw_experiment_assignment WHERE customer_id <> 'C_TEST_QA'"
    ).fetchone()[0]
    exp_post_join = con.execute("SELECT COUNT(*) FROM experiment_users_clean").fetchone()[0]
    assert delivered_pre_join == delivered_post_join, (
        f"Join multiplication in clean_delivered_orders: {delivered_pre_join} vs {delivered_post_join}"
    )
    assert exp_pre_join == exp_post_join, (
        f"Join multiplication in experiment_users_clean: {exp_pre_join} vs {exp_post_join}"
    )
    print(f"Join check OK: clean_delivered_orders={delivered_post_join:,} (pre={delivered_pre_join:,})")
    print(f"Join check OK: experiment_users_clean={exp_post_join:,} (pre={exp_pre_join:,})")

    results: dict[str, pd.DataFrame] = {}
    for i in range(1, 13):
        key = f"q{i:02d}"
        sql_text = (SQL_DIR / f"{key}.sql").read_text(encoding="utf-8")
        df = con.execute(sql_text).df()
        results[key] = df
        print(f"\n=== {key.upper()} ===")
        print(df.to_string(index=False))

    return audit_df, results


def pandas_crosscheck(duck_results: dict[str, pd.DataFrame], costs: dict) -> list[dict]:
    """Recompute all 12 answers independently using pandas and compare with DuckDB."""
    o = pd.read_csv(ROOT / "orders.csv", dtype={"created_at": str}, low_memory=False)
    stores = pd.read_csv(ROOT / "stores.csv")
    customers = pd.read_csv(ROOT / "customers.csv")
    rider_cost = pd.read_csv(ROOT / "cost_rider_by_hour.csv")
    exp = pd.read_csv(ROOT / "experiment_assignment.csv")

    gross_margin = float(costs["gross_margin_on_goods"])
    pkg_cost = float(costs["packaging_cost_per_order"])
    store_cost_per_night = float(costs["night_store_cost_per_store_per_night_inr"])

    city_map = {
        "bengaluru": "Bengaluru",
        "bangalore": "Bengaluru",
        "blr": "Bengaluru",
        "mumbai": "Mumbai",
        "bombay": "Mumbai",
        "gurugram": "Gurugram",
        "gurgaon": "Gurugram",
        "hyderabad": "Hyderabad",
        "hyd": "Hyderabad",
    }

    # UTC -> IST conversion BEFORE any filter
    is_utc = o["created_at"].str.strip().str.endswith("Z")
    ts_utc = pd.to_datetime(o["created_at"].where(is_utc), utc=True, errors="coerce")
    ts_ist_utc = ts_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    ts_ist_app = pd.to_datetime(o["created_at"].where(~is_utc), errors="coerce")
    o["created_at_ist"] = ts_ist_app.fillna(ts_ist_utc)
    o["city_clean"] = o["city"].str.strip().str.lower().map(city_map)
    o["is_utc"] = is_utc

    # Exact duplicate count & dedup by order_id (prefer app over legacy_pos, canonical city)
    q11_utc = int(is_utc.sum())
    exact_dups = int(o.drop(columns=["created_at_ist", "city_clean", "is_utc"]).duplicated().sum())

    o["src_rank"] = (o["source_system"] != "app").astype(int)
    o["city_rank"] = (o["city"] != o["city_clean"]).astype(int)
    o_sorted = o.sort_values(["order_id", "src_rank", "city_rank", "created_at", "city"])
    o_dedup = o_sorted.drop_duplicates(subset=["order_id"], keep="first").copy()
    q10_dups = len(o) - len(o_dedup)

    # Separate refunds and remove test rows
    refs = o_dedup[(o_dedup["status"] == "REFUNDED") & (~o_dedup["is_test"])].copy()
    refs["base_order_id"] = refs["order_id"].str.replace(r"-R$", "", regex=True)
    refs_agg = refs[["base_order_id", "gmv"]].rename(
        columns={"base_order_id": "order_id", "gmv": "refund_gmv_signed"}
    )
    refs_agg["refunded_gmv"] = refs_agg["refund_gmv_signed"].abs()

    deliv = o_dedup[(o_dedup["status"] == "DELIVERED") & (~o_dedup["is_test"])].copy()
    deliv = deliv.merge(refs_agg[["order_id", "refunded_gmv"]], on="order_id", how="left")
    deliv["refunded_gmv"] = deliv["refunded_gmv"].fillna(0.0)
    deliv["net_gmv"] = deliv["gmv"] - deliv["refunded_gmv"]
    deliv["hour_ist"] = deliv["created_at_ist"].dt.hour
    deliv["date_ist"] = deliv["created_at_ist"].dt.date
    deliv["is_night"] = deliv["hour_ist"].between(0, 3)
    deliv["is_since_launch"] = deliv["created_at_ist"] >= pd.Timestamp("2026-09-28 00:00:00")
    deliv["net_revenue"] = gross_margin * (deliv["gmv"] - deliv["discount"]) + deliv["delivery_fee"]
    deliv["net_revenue_after_refunds"] = (
        gross_margin * (deliv["gmv"] - deliv["refunded_gmv"] - deliv["discount"]) + deliv["delivery_fee"]
    )
    deliv = deliv.merge(rider_cost, left_on="hour_ist", right_on="hour", how="left")
    deliv["packaging_cost"] = pkg_cost

    sl = deliv[deliv["is_since_launch"]].copy()
    sl_night = sl[sl["is_night"]]
    sl_day = sl[~sl["is_night"]]

    # Full store-night grid since launch
    all_nights = pd.date_range("2026-09-28", sl["created_at_ist"].max().normalize(), freq="D").date
    enabled_stores = stores[stores["night_enabled"]].copy()
    total_store_nights = len(enabled_stores) * len(all_nights)
    total_store_cost = total_store_nights * store_cost_per_night

    # Experiment users
    exp_clean = exp.merge(customers[["customer_id"]], on="customer_id", how="inner")
    exp_clean = exp_clean[exp_clean["customer_id"] != "C_TEST_QA"]
    user_night = sl_night.groupby("customer_id").size().rename("night_orders").reset_index()
    exp_merged = exp_clean.merge(user_night, on="customer_id", how="left")
    exp_merged["night_orders"] = exp_merged["night_orders"].fillna(0)
    exp_rates = exp_merged.groupby("experiment_group")["night_orders"].mean()
    fd_rate = float(exp_rates["free_delivery"])
    ctrl_rate = float(exp_rates["control"])
    lift_pct = 100.0 * (fd_rate - ctrl_rate) / ctrl_rate

    checks: list[dict] = []

    def check(label: str, duck_val: float, pd_val: float, tol: float = 0.02) -> None:
        diff = abs(float(duck_val) - float(pd_val))
        ok = diff <= tol
        checks.append({
            "check": label,
            "duckdb": round(float(duck_val), 6),
            "pandas": round(float(pd_val), 6),
            "diff": round(float(diff), 6),
            "match": ok,
        })

    # Q01
    check("Q01 delivered orders (16w)", duck_results["q01"].iloc[0]["delivered_orders_all_16_weeks"], len(deliv), tol=0)
    # Q02
    pd_q02 = sl.groupby("city_clean")["net_gmv"].sum().sort_values(ascending=False)
    for _, row in duck_results["q02"].iterrows():
        check(f"Q02 net GMV {row['city']}", row["net_gmv_inr"], pd_q02[row["city"]], tol=0.05)
    # Q03
    check("Q03 night share %", duck_results["q03"].iloc[0]["night_share_pct"], 100.0 * len(sl_night) / len(sl), tol=0.001)
    # Q04
    for _, row in duck_results["q04"].iterrows():
        sub = sl_night if row["daypart"] == "night" else sl_day
        check(f"Q04 AOV {row['daypart']}", row["avg_order_value_gmv_inr"], sub["gmv"].mean(), tol=0.02)
    # Q05
    for _, row in duck_results["q05"].iterrows():
        sub = sl_night if row["daypart"] == "night" else sl_day
        check(
            f"Q05 on-time % {row['daypart']}",
            row["on_time_pct"],
            100.0 * (sub["delivered_minutes"] <= sub["promised_minutes"]).mean(),
            tol=0.02,
        )
    # Q06
    for _, row in duck_results["q06"].iterrows():
        sub = sl_night if row["daypart"] == "night" else sl_day
        sc = total_store_cost if row["daypart"] == "night" else 0.0
        cm = (sub["net_revenue"].sum() - sub["rider_cost_per_order"].sum() - sub["packaging_cost"].sum() - sc) / len(sub)
        check(f"Q06 CM/order {row['daypart']}", row["contribution_margin_per_order_inr"], cm, tol=0.02)
        cm_ref = (sub["net_revenue_after_refunds"].sum() - sub["rider_cost_per_order"].sum() - sub["packaging_cost"].sum() - sc) / len(sub)
        check(f"Q06 CM/order after refunds {row['daypart']}", row["cm_per_order_after_refunds_inr"], cm_ref, tol=0.02)
    # Q07
    for _, row in duck_results["q07"].iterrows():
        c = row["city"]
        sub = sl_night[sl_night["city_clean"] == c]
        n_stores = int((enabled_stores["city"] == c).sum())
        sc = n_stores * len(all_nights) * store_cost_per_night
        cm = (sub["net_revenue"].sum() - sub["rider_cost_per_order"].sum() - sub["packaging_cost"].sum() - sc) / len(sub)
        check(f"Q07 CM/night order {c}", row["cm_per_night_order_inr"], cm, tol=0.02)
    # Q08
    cn = sl_night.groupby("customer_id").size()
    check("Q08 night repeat rate %", duck_results["q08"].iloc[0]["night_repeat_rate_pct"], 100.0 * (cn >= 2).mean(), tol=0.02)
    # Q09
    for _, row in duck_results["q09"].iterrows():
        sub = sl_night if row["daypart"] == "night" else sl_day
        check(f"Q09 refund rate % {row['daypart']}", row["refund_rate_gmv_pct"], 100.0 * sub["refunded_gmv"].sum() / sub["gmv"].sum(), tol=0.002)
    # Q10
    q10_total = duck_results["q10"].loc[duck_results["q10"]["category"] == "total_removed", "rows_removed"].iloc[0]
    q10_exact = duck_results["q10"].loc[duck_results["q10"]["category"] == "exact_full_row_copies", "rows_removed"].iloc[0]
    check("Q10 total duplicates removed", q10_total, q10_dups, tol=0)
    check("Q10 exact duplicates", q10_exact, exact_dups, tol=0)
    # Q11
    check("Q11 UTC raw rows", duck_results["q11"].iloc[0]["utc_raw_rows_by_z_suffix"], q11_utc, tol=0)
    # Q12
    for _, row in duck_results["q12"].iterrows():
        grp = row["experiment_group"]
        check(f"Q12 night orders/user {grp}", row["night_orders_per_assigned_user"], float(exp_rates[grp]), tol=1e-5)
    check("Q12 lift %", duck_results["q12"].iloc[0]["free_delivery_lift_pct"], lift_pct, tol=0.02)

    return checks


def main() -> None:
    REPORTS_DIR.mkdir(exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    costs = load_cost_sheet()
    con = duckdb.connect(str(DB_PATH))
    try:
        audit_df, results = run_duckdb_pipeline(con)
    finally:
        con.close()

    print("\n=== DATA QUALITY AUDIT ===")
    print(audit_df.to_string(index=False))

    print("\n=== PANDAS CROSS-CHECK ===")
    checks = pandas_crosscheck(results, costs)
    mismatches = [c for c in checks if not c["match"]]
    for c in checks:
        status = "OK" if c["match"] else "MISMATCH"
        print(f"  [{status}] {c['check']}: duckdb={c['duckdb']} vs pandas={c['pandas']} (diff={c['diff']})")

    if mismatches:
        raise RuntimeError(f"Found {len(mismatches)} mismatch(es) between DuckDB and pandas!")
    print(f"\nAll {len(checks)} cross-checks PASSED with zero mismatches.")

    payload = {
        "audit": audit_df.to_dict(orient="records"),
        "questions": {k: v.to_dict(orient="records") for k, v in results.items()},
        "crosscheck": checks,
    }
    out_path = REPORTS_DIR / "results.json"
    out_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    print(f"Saved results to {out_path}")


if __name__ == "__main__":
    main()
