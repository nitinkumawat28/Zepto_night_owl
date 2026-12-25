"""
export_powerbi_data.py - Exports a clean star-schema dataset from zippto.duckdb
into powerbi/data/ for direct import into Power BI Desktop (no raw mess).
"""

from __future__ import annotations

from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "zippto.duckdb"
OUT_DIR = ROOT / "powerbi" / "data"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        exports = {
            "fact_orders.csv": """
                SELECT
                    o.order_id,
                    o.order_date_ist,
                    o.created_at_ist,
                    o.order_hour_ist,
                    CASE
                        WHEN o.order_hour_ist BETWEEN 0 AND 3 THEN '00-03 Night'
                        WHEN o.order_hour_ist BETWEEN 4 AND 5 THEN '04-05 Early AM'
                        WHEN o.order_hour_ist BETWEEN 6 AND 21 THEN '06-21 Core Day'
                        ELSE '22-23 Late Eve'
                    END AS hour_band,
                    o.daypart,
                    o.is_night,
                    o.is_since_launch,
                    FLOOR(DATEDIFF('day', DATE '2026-08-03', o.order_date_ist) / 7)::INT + 1 AS week_num,
                    o.city,
                    o.store_id,
                    o.rider_id,
                    o.customer_id,
                    u.experiment_group,
                    o.promo_code,
                    o.promised_minutes,
                    o.delivered_minutes,
                    o.is_on_time,
                    o.has_refund,
                    ROUND(o.gmv, 2) AS gmv,
                    ROUND(o.refunded_gmv, 2) AS refunded_gmv,
                    ROUND(o.net_gmv, 2) AS net_gmv,
                    ROUND(o.discount, 2) AS discount,
                    ROUND(o.delivery_fee, 2) AS delivery_fee,
                    ROUND(o.net_revenue, 2) AS net_revenue,
                    ROUND(o.net_revenue_after_refunds, 2) AS net_revenue_after_refunds,
                    ROUND(o.rider_cost, 2) AS rider_cost,
                    ROUND(o.packaging_cost, 2) AS packaging_cost
                FROM clean_delivered_orders o
                INNER JOIN experiment_users_clean u
                    ON o.customer_id = u.customer_id
            """,
            "fact_store_nights.csv": """
                SELECT
                    store_id,
                    city,
                    night_date,
                    FLOOR(DATEDIFF('day', DATE '2026-08-03', night_date) / 7)::INT + 1 AS week_num,
                    night_orders,
                    night_store_cost_inr
                FROM night_store_nights
                ORDER BY night_date, store_id
            """,
            "dim_customers.csv": """
                SELECT
                    customer_id,
                    city,
                    signup_date,
                    experiment_group,
                    assigned_at
                FROM experiment_users_clean
                ORDER BY customer_id
            """,
            "dim_stores.csv": """
                SELECT store_id, city, night_enabled
                FROM raw_stores
                ORDER BY store_id
            """,
            "dim_riders.csv": """
                SELECT rider_id, city
                FROM raw_riders
                ORDER BY rider_id
            """,
            "dim_date.csv": """
                SELECT
                    CAST(gs.d AS DATE) AS date_ist,
                    FLOOR(DATEDIFF('day', DATE '2026-08-03', CAST(gs.d AS DATE)) / 7)::INT + 1 AS week_num,
                    STRFTIME(CAST(gs.d AS DATE), '%a') AS day_name,
                    (CAST(gs.d AS DATE) >= DATE '2026-09-28') AS is_since_launch,
                    CASE WHEN CAST(gs.d AS DATE) >= DATE '2026-09-28' THEN 'Post-Launch (W9-W16)' ELSE 'Pre-Launch (W1-W8)' END AS period
                FROM GENERATE_SERIES(DATE '2026-08-03', DATE '2026-11-22', INTERVAL 1 DAY) AS gs(d)
                ORDER BY date_ist
            """,
        }

        for filename, query in exports.items():
            out_file = OUT_DIR / filename
            con.execute(f"COPY ({query}) TO '{out_file.as_posix()}' (HEADER, DELIMITER ',')")
            cnt = con.execute(f"SELECT COUNT(*) FROM ({query})").fetchone()[0]
            print(f"Exported {filename}: {cnt:,} rows ({out_file.stat().st_size:,} bytes)")
    finally:
        con.close()


if __name__ == "__main__":
    main()
