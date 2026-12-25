# Power BI Desktop Setup Guide — Zippto Night Owl

Because Power BI cloud links require your own Microsoft 365 / Power BI Service sign-in, this folder contains a **ready-to-import star-schema package** so you can build, edit, and publish the dashboard yourself in ~5 minutes.

## 1. Load cleaned data (`powerbi/data/`)
Open **Power BI Desktop → Get Data → Text/CSV** and load all 6 cleaned files:
- `fact_orders.csv` (316,981 delivered non-test orders, UTC→IST fixed, refunds linked)
- `fact_store_nights.csv` (896 store-nights since launch × ₹2,300)
- `dim_customers.csv` (42,000 assigned users with `experiment_group`)
- `dim_stores.csv` (28 stores with `night_enabled`)
- `dim_riders.csv` (240 riders)
- `dim_date.csv` (112-day calendar `2026-08-03` to `2026-11-22`, W1–W16)

## 2. Create Star-Schema Relationships (Model view)
- `dim_date[date_ist]` → `fact_orders[order_date_ist]` (1 : *)
- `dim_date[date_ist]` → `fact_store_nights[night_date]` (1 : *)
- `dim_customers[customer_id]` → `fact_orders[customer_id]` (1 : *)
- `dim_stores[store_id]` → `fact_orders[store_id]` (1 : *)
- `dim_stores[store_id]` → `fact_store_nights[store_id]` (1 : *)
- `dim_riders[rider_id]` → `fact_orders[rider_id]` (1 : *)

## 3. Apply Theme & Add Measures
- **View → Themes → Browse for themes** → select [zippto_theme.json](zippto_theme.json).
- **Home → Enter Data** → create an empty table named `_Measures`, then paste the measures from [dax_measures.dax](dax_measures.dax).

## 4. Recommended Report Layout (matches M5)
- **Top Slicers:** `dim_stores[city]`, `fact_orders[hour_band]`, `dim_date[period]` / `week_num`, `dim_customers[experiment_group]`
- **KPI Cards:** `Orders`, `Gross GMV`, `AOV`, `Contribution Margin / Order`, `Repeat Rate %`, `On-Time %`
- **Visuals:**
  1. Column chart: `dim_date[week_num]` vs `Orders` (legend: `experiment_group`)
  2. Clustered bar chart: `dim_stores[city]` vs `Contribution Margin / Order`
  3. Matrix drill-down: `city → hour_band → week_num` with `Orders`, `Net GMV`, `AOV`, `Contribution Margin / Order`, `On-Time %`, `Refund Rate %`
- **Publish for editable link:** Click **Publish** in Power BI Desktop → choose your workspace → **Share** with Edit permissions.

> Need an instant clickable preview right now? Open [dashboard/index.html](../dashboard/index.html) in any browser.
