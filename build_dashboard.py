"""
build_dashboard.py - Bundles dashboard/data.json + reports/m2_m4_results.json +
reports/results.json into an upgraded, self-contained multi-tab HTML dashboard
at dashboard/index.html. Works offline with zero external CDN dependencies.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DASH_DIR = ROOT / "dashboard"
REPORTS_DIR = ROOT / "reports"


def build_night_repeat_lookup(path: Path) -> dict:
    """Compute exact distinct-customer night repeat rates (W9-W16) by all, city, store, group."""
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            wk = int(r["week_num"])
            if wk >= 9:
                rows.append((r["city"], r["store_id"], r["experiment_group"], r["cust_key"], int(r["night_orders"])))

    def rate(subset):
        totals = {}
        for _, _, _, cid, cnt in subset:
            totals[cid] = totals.get(cid, 0) + cnt
        n_cust = len(totals)
        n_rep = sum(1 for v in totals.values() if v >= 2)
        return {"cust": n_cust, "rep": n_rep, "pct": round(100.0 * n_rep / n_cust, 2) if n_cust else 0.0}

    out = {"ALL": rate(rows), "by_city": {}, "by_store": {}, "by_group": {}}
    for c in sorted({r[0] for r in rows}):
        out["by_city"][c] = rate([r for r in rows if r[0] == c])
    for s in sorted({r[1] for r in rows}):
        out["by_store"][s] = rate([r for r in rows if r[1] == s])
    for g in sorted({r[2] for r in rows}):
        out["by_group"][g] = rate([r for r in rows if r[2] == g])
    return out


def main() -> None:
    dash_data = json.loads((DASH_DIR / "data.json").read_text(encoding="utf-8"))
    m2_m4 = json.loads((REPORTS_DIR / "m2_m4_results.json").read_text(encoding="utf-8"))
    results = json.loads((REPORTS_DIR / "results.json").read_text(encoding="utf-8"))
    night_rep_lookup = build_night_repeat_lookup(DASH_DIR / "night_repeat.csv")

    payload = {
        **dash_data,
        "night_repeat_lookup": night_rep_lookup,
        "m2": {
            "by_hour_band": m2_m4["m2_by_hour_band"],
            "by_hour_band_city": m2_m4["m2_by_hour_band_city"],
            "night_var_vs_fixed": m2_m4["m2_night_var_vs_fixed"],
            "consolidation": m2_m4["m2_consolidation_scenarios"],
        },
        "m4": {
            "srm": m2_m4["m4_srm"],
            "pre_balance": m2_m4["m4_pre_balance"],
            "effects": m2_m4["m4_effects"],
            "novelty_weekly": m2_m4["m4_novelty_weekly"],
        },
        "audit": results["audit"],
    }
    embedded_json = json.dumps(payload)

    html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Zippto Night Owl — Executive Analytics Dashboard</title>
  <style>
    :root {
      --bg: #f4f6fb;
      --card: #ffffff;
      --text: #111827;
      --muted: #64748b;
      --border: #e2e8f0;
      --accent: #4f46e5;
      --accent-soft: #eef2ff;
      --good: #059669;
      --good-soft: #ecfdf5;
      --bad: #dc2626;
      --bad-soft: #fef2f2;
      --warn: #d97706;
      --warn-soft: #fffbeb;
      --slate: #475569;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }
    header {
      background: #0f172a;
      color: #f8fafc;
      padding: 16px 26px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }
    header h1 { margin: 0; font-size: 19px; font-weight: 650; }
    header .sub { font-size: 12.5px; color: #94a3b8; margin-top: 2px; }
    .tabs {
      display: flex;
      gap: 6px;
      background: #1e293b;
      padding: 4px;
      border-radius: 9px;
      flex-wrap: wrap;
    }
    .tab-btn {
      width: auto;
      border: 0;
      background: transparent;
      color: #cbd5e1;
      padding: 7px 14px;
      border-radius: 6px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
    }
    .tab-btn.active { background: var(--accent); color: #fff; }
    .container { max-width: 1340px; margin: 18px auto; padding: 0 20px 44px; }
    .page { display: none; }
    .page.active { display: block; }
    .filters {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 13px 16px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }
    .filter-group label {
      display: block;
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 5px;
      letter-spacing: 0.04em;
    }
    select, button.action {
      width: 100%;
      padding: 8px 10px;
      border: 1px solid var(--border);
      border-radius: 7px;
      font-size: 13px;
      background: #fff;
      color: var(--text);
    }
    button.action {
      background: var(--accent-soft);
      color: var(--accent);
      border-color: #c7d2fe;
      font-weight: 600;
      cursor: pointer;
    }
    button.action:hover { background: #e0e7ff; }
    button.csv-btn {
      width: auto;
      padding: 5px 12px;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: #fff;
      color: var(--text);
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    button.csv-btn:hover { background: #f1f5f9; }
    .insight-banner {
      background: var(--accent-soft);
      border: 1px solid #c7d2fe;
      border-left: 4px solid var(--accent);
      border-radius: 8px;
      padding: 11px 15px;
      font-size: 13px;
      margin-bottom: 16px;
      color: #1e1b4b;
    }
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
      gap: 13px;
      margin-bottom: 16px;
    }
    .kpi {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 13px 15px;
    }
    .kpi .label { font-size: 11.5px; color: var(--muted); font-weight: 600; }
    .kpi .value { font-size: 23px; font-weight: 700; margin-top: 4px; letter-spacing: -0.02em; }
    .kpi .note { font-size: 11px; color: var(--muted); margin-top: 3px; }
    .pos { color: var(--good); }
    .neg { color: var(--bad); }
    .grid-2 {
      display: grid;
      grid-template-columns: 1.35fr 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }
    .grid-2-eq {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }
    @media (max-width: 960px) {
      .grid-2, .grid-2-eq { grid-template-columns: 1fr; }
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 18px;
      margin-bottom: 16px;
    }
    .card h2 {
      margin: 0 0 12px;
      font-size: 14.5px;
      font-weight: 650;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }
    .card h2 span.hint { font-size: 12px; color: var(--muted); font-weight: 400; }
    svg { width: 100%; height: auto; display: block; }
    table { width: 100%; border-collapse: collapse; font-size: 12.8px; }
    th, td { padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: right; }
    th:first-child, td:first-child { text-align: left; }
    th {
      font-size: 11px;
      text-transform: uppercase;
      color: var(--muted);
      letter-spacing: 0.03em;
      background: #f8fafc;
    }
    tr.drill { cursor: pointer; }
    tr.drill:hover { background: var(--accent-soft); }
    .badge {
      display: inline-block;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      white-space: nowrap;
    }
    .badge.pos { background: var(--good-soft); color: #065f46; }
    .badge.neg { background: var(--bad-soft); color: #991b1b; }
    .badge.warn { background: var(--warn-soft); color: #92400e; }
    .badge.neutral { background: #f1f5f9; color: #334155; }
    .toolbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 10px;
    }
    .pills { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; font-size: 12px; color: var(--muted); }
    .pill {
      padding: 4px 10px;
      border: 1px solid var(--border);
      border-radius: 999px;
      background: #fff;
      cursor: pointer;
      font-size: 12px;
      width: auto;
      color: var(--text);
    }
    .pill.active { background: var(--accent); color: #fff; border-color: var(--accent); }
    .toggle-wrap {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      font-weight: 600;
      color: var(--text);
      padding-top: 20px;
    }
    .toggle-wrap input { width: 15px; height: 15px; accent-color: var(--accent); cursor: pointer; }
    .funnel-row {
      display: grid;
      grid-template-columns: 230px 1fr 110px;
      align-items: center;
      gap: 12px;
      margin-bottom: 9px;
      font-size: 13px;
    }
    .funnel-bar-bg { background: #e2e8f0; border-radius: 6px; height: 22px; overflow: hidden; }
    .funnel-bar { height: 100%; border-radius: 6px; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Zippto Night Owl — Executive Analytics Dashboard</h1>
      <div class="sub">Cleaned DuckDB data · Weeks 1–16 (Aug 3 – Nov 22, 2026 IST) · Night launched Week 9</div>
    </div>
    <nav class="tabs" role="tablist">
      <button class="tab-btn active" data-page="overview">Overview</button>
      <button class="tab-btn" data-page="economics">Unit Economics</button>
      <button class="tab-btn" data-page="experiment">Experiment &amp; Novelty</button>
      <button class="tab-btn" data-page="quality">Data Quality</button>
    </nav>
  </header>

  <div class="container">
    <!-- OVERVIEW PAGE -->
    <section class="page active" id="page-overview">
      <div class="filters">
        <div class="filter-group">
          <label for="fCity">City</label>
          <select id="fCity"></select>
        </div>
        <div class="filter-group">
          <label for="fStore">Store (City → Store)</label>
          <select id="fStore"></select>
        </div>
        <div class="filter-group">
          <label for="fBand">Hour Band</label>
          <select id="fBand"></select>
        </div>
        <div class="filter-group">
          <label for="fWeek">Week / Period</label>
          <select id="fWeek"></select>
        </div>
        <div class="filter-group">
          <label for="fGroup">Experiment Group</label>
          <select id="fGroup"></select>
        </div>
        <div class="filter-group">
          <div class="toggle-wrap">
            <input type="checkbox" id="fAfterRef" />
            <label for="fAfterRef" style="margin:0;text-transform:none;font-size:12px;letter-spacing:0;cursor:pointer;">Deduct refunds from CM</label>
          </div>
        </div>
        <div class="filter-group" style="display:flex;align-items:flex-end;">
          <button class="action" id="btnReset">Reset Filters</button>
        </div>
      </div>

      <div class="insight-banner" id="insightBanner"></div>
      <div class="kpis" id="kpiRow"></div>

      <div class="grid-2">
        <div class="card">
          <h2>
            Weekly Trend
            <span class="pills">
              <select id="trendMetric" style="width:auto;padding:4px 8px;font-size:12px;">
                <option value="orders">Orders</option>
                <option value="gmv">Gross GMV (₹)</option>
                <option value="aov">AOV (₹)</option>
                <option value="cmPerOrd">CM / Order (₹)</option>
                <option value="onTimePct">On-Time %</option>
              </select>
            </span>
          </h2>
          <svg id="chartWeekly" viewBox="0 0 640 250"></svg>
        </div>
        <div class="card">
          <h2>Contribution Margin / Order by City <span class="hint">Click bar to filter</span></h2>
          <svg id="chartCityCM" viewBox="0 0 460 250"></svg>
        </div>
      </div>

      <div class="card">
        <h2>
          Drill-Down Explorer
          <button class="csv-btn" id="btnExportCSV">Export Table CSV</button>
        </h2>
        <div class="toolbar">
          <div class="pills">
            <span>Group by:</span>
            <button class="pill active" data-dim="city">City</button>
            <button class="pill" data-dim="store_id">Store</button>
            <button class="pill" data-dim="hour_band">Hour Band</button>
            <button class="pill" data-dim="week_num">Week</button>
            <button class="pill" data-dim="experiment_group">Experiment Group</button>
          </div>
          <span class="hint" id="drillHint" style="font-size:12px;color:var(--muted);">Click any row to drill in</span>
        </div>
        <div style="overflow-x:auto;">
          <table id="drillTable">
            <thead>
              <tr>
                <th id="dimHeader">City</th>
                <th>Orders</th>
                <th>Gross GMV (₹)</th>
                <th>Net GMV (₹)</th>
                <th>AOV (₹)</th>
                <th>Net Rev/Ord (₹)</th>
                <th>CM/Ord (₹)</th>
                <th>Total CM (₹)</th>
                <th>On-Time %</th>
                <th>Refund %</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- UNIT ECONOMICS PAGE -->
    <section class="page" id="page-economics">
      <div class="insight-banner">
        <strong>Core takeaway:</strong> Night orders are <strong>variable-margin positive (+₹48.71/order)</strong> before fixed store overhead. They lose <strong>−₹21.52/order</strong> overall solely because <strong>₹2,060,800</strong> in fixed night store cost (16 stores × 56 nights × ₹2,300) sits over low order density in Gurugram and Hyderabad.
      </div>
      <div class="grid-2-eq">
        <div class="card">
          <h2>
            Night Order Margin Waterfall (₹ / Order)
            <select id="wfCity" style="width:auto;padding:4px 8px;font-size:12px;">
              <option value="ALL">All 4 Cities</option>
              <option value="Bengaluru">Bengaluru</option>
              <option value="Mumbai">Mumbai</option>
              <option value="Gurugram">Gurugram</option>
              <option value="Hyderabad">Hyderabad</option>
            </select>
          </h2>
          <svg id="chartWaterfall" viewBox="0 0 560 275"></svg>
        </div>
        <div class="card">
          <h2>Night Orders / Store-Night vs. Break-Even <span class="hint">4 night stores/city × 56 nights</span></h2>
          <svg id="chartBreakeven" viewBox="0 0 560 275"></svg>
        </div>
      </div>
      <div class="card">
        <h2>Hour Band × City Unit Economics (Since Launch, W9–W16)</h2>
        <div style="overflow-x:auto;">
          <table id="ueTable">
            <thead>
              <tr>
                <th>Hour Band</th>
                <th>City</th>
                <th>Orders</th>
                <th>Avg GMV</th>
                <th>Avg Net Rev</th>
                <th>Rider</th>
                <th>Pkg</th>
                <th>Store Cost</th>
                <th>CM / Order</th>
                <th>Total CM (₹)</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- EXPERIMENT & NOVELTY PAGE -->
    <section class="page" id="page-experiment">
      <div class="insight-banner">
        <strong>Experiment verdict: Pause / stop blanket free delivery and monitor.</strong> Randomisation passed cleanly (SRM p = 0.3389). Lift fell from <strong>+36.57% (W9)</strong> and <strong>+27.19% (W10)</strong> to <strong>+10–14% (W11–W14)</strong>, softening to <strong>+7.47% (W15, p = 0.062)</strong> and <strong>−0.03% (W16, p = 0.994)</strong> — strong evidence of novelty decay — while cutting variable margin by <strong>−₹12.48 per assigned user (−30.96%)</strong>.
      </div>
      <div class="kpis" id="expKpis"></div>
      <div class="grid-2">
        <div class="card">
          <h2>Week-by-Week Novelty Decay (Lift % vs. Control) <span class="hint">Red = not significant (p ≥ 0.05)</span></h2>
          <svg id="chartNovelty" viewBox="0 0 640 260"></svg>
        </div>
        <div class="card">
          <h2>Randomisation &amp; Balance Check</h2>
          <table id="srmTable">
            <thead>
              <tr><th>City</th><th>Free Delivery</th><th>Control</th><th>FD Share %</th></tr>
            </thead>
            <tbody></tbody>
          </table>
          <div style="margin-top:14px;font-size:12.5px;color:var(--muted);" id="balanceNotes"></div>
        </div>
      </div>
      <div class="card">
        <h2>Full Treatment Effects Table (All 42,000 Assigned Users, W9–W16)</h2>
        <div style="overflow-x:auto;">
          <table id="effectsTable">
            <thead>
              <tr>
                <th>Metric</th>
                <th>Free Delivery</th>
                <th>Control</th>
                <th>Diff</th>
                <th>Lift %</th>
                <th>95% CI</th>
                <th>p-value</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- DATA QUALITY PAGE -->
    <section class="page" id="page-quality">
      <div class="insight-banner">
        <strong>Cleaning integrity:</strong> Zero raw files modified. UTC→IST conversion ran <strong>before</strong> any night/launch filter (102,224 rows). Join-safety checks confirmed zero row multiplication. All <strong>27/27 DuckDB ↔ pandas cross-checks passed</strong>.
      </div>
      <div class="grid-2-eq">
        <div class="card">
          <h2>Row Reconciliation Funnel (orders.csv)</h2>
          <div id="dqFunnel"></div>
        </div>
        <div class="card">
          <h2>Audit Counts &amp; Checks</h2>
          <table id="dqTable">
            <thead><tr><th>Audit Metric</th><th>Count / Value</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </section>
  </div>

  <script>
    const DATA = __DATA_JSON__;

    const fmtInt = (n) => Math.round(n).toLocaleString("en-IN");
    const fmtINR = (n) => (n < 0 ? "-₹" : "₹") + Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const fmtINR0 = (n) => (n < 0 ? "-₹" : "₹") + Math.abs(Math.round(n)).toLocaleString("en-IN");
    const fmtPct = (n) => n.toFixed(2) + "%";

    let drillDim = "city";
    let lastTableRows = [];

    // Tabs
    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById("page-" + btn.dataset.page).classList.add("active");
      });
    });

    // Overview Filters
    function fillSelect(id, options, allLabel) {
      document.getElementById(id).innerHTML =
        `<option value="ALL">${allLabel}</option>` +
        options.map(o => `<option value="${o.value}">${o.label}</option>`).join("");
    }
    fillSelect("fCity", DATA.cities.map(c => ({ value: c, label: c })), "All Cities");
    function refreshStoreOptions() {
      const city = document.getElementById("fCity").value;
      const cur = document.getElementById("fStore").value || "ALL";
      const stores = city === "ALL"
        ? DATA.stores
        : Array.from(new Set(DATA.cube.filter(r => r.city === city).map(r => r.store_id))).sort();
      fillSelect("fStore", stores.map(s => ({ value: s, label: s })), "All Stores");
      document.getElementById("fStore").value = stores.includes(cur) ? cur : "ALL";
    }
    refreshStoreOptions();
    fillSelect("fBand", DATA.hour_bands.map(b => ({ value: b, label: b })), "All Hour Bands");
    fillSelect("fWeek", [
      { value: "POST", label: "Since Launch (W9–W16)" },
      { value: "PRE", label: "Pre-Launch (W1–W8)" },
      ...DATA.weeks.map(w => ({ value: String(w), label: `Week ${w}${w >= 9 ? " (Post)" : ""}` }))
    ], "All Weeks (W1–W16)");
    fillSelect("fGroup", [
      { value: "free_delivery", label: "free_delivery" },
      { value: "control", label: "control" }
    ], "All Groups");
    document.getElementById("fWeek").value = "POST";

    function getFilters() {
      return {
        city: document.getElementById("fCity").value,
        store: document.getElementById("fStore").value,
        band: document.getElementById("fBand").value,
        week: document.getElementById("fWeek").value,
        group: document.getElementById("fGroup").value,
        afterRef: document.getElementById("fAfterRef").checked,
      };
    }

    function weekMatches(w, fWeek) {
      if (fWeek === "ALL") return true;
      if (fWeek === "POST") return w >= 9;
      if (fWeek === "PRE") return w <= 8;
      return String(w) === fWeek;
    }

    function filterCube(f, ignoreGroup = false) {
      return DATA.cube.filter(r =>
        (f.city === "ALL" || r.city === f.city) &&
        (f.store === "ALL" || r.store_id === f.store) &&
        (f.band === "ALL" || r.hour_band === f.band) &&
        weekMatches(r.week_num, f.week) &&
        (ignoreGroup || f.group === "ALL" || r.experiment_group === f.group)
      );
    }

    function storeCostFor(f, overrideCity = null, overrideBand = null, overrideWeek = null, overrideStore = null, overrideGroup = null) {
      const band = overrideBand !== null ? overrideBand : f.band;
      if (band !== "ALL" && band !== "00-03 Night") return 0;
      const city = overrideCity !== null ? overrideCity : f.city;
      const store = overrideStore !== null ? overrideStore : f.store;
      const wk = overrideWeek !== null ? String(overrideWeek) : f.week;
      const grp = overrideGroup !== null ? overrideGroup : f.group;

      const scRows = DATA.store_cost.filter(r =>
        (city === "ALL" || r.city === city) &&
        (store === "ALL" || r.store_id === store) &&
        weekMatches(r.week_num, wk)
      );
      if (grp === "ALL") {
        return scRows.reduce((s, r) => s + r.store_cost, 0);
      }
      // Allocate night store cost proportionally by night-order share within each (store_id, week_num)
      const totMap = new Map();
      const selMap = new Map();
      DATA.cube.forEach(r => {
        if (r.hour_band !== "00-03 Night") return;
        if (city !== "ALL" && r.city !== city) return;
        if (store !== "ALL" && r.store_id !== store) return;
        if (!weekMatches(r.week_num, wk)) return;
        const k = r.store_id + "|" + r.week_num;
        totMap.set(k, (totMap.get(k) || 0) + r.orders);
        if (r.experiment_group === grp) selMap.set(k, (selMap.get(k) || 0) + r.orders);
      });
      return scRows.reduce((s, r) => {
        const k = r.store_id + "|" + r.week_num;
        const tot = totMap.get(k) || 0;
        return s + (tot > 0 ? r.store_cost * ((selMap.get(k) || 0) / tot) : 0);
      }, 0);
    }

    function repeatRateFor(f) {
      const isPre = f.week === "PRE" || (f.week !== "ALL" && f.week !== "POST" && Number(f.week) < 9);
      if (isPre) return { isNA: true, note: "No night delivery pre-launch" };
      const lu = DATA.night_repeat_lookup;
      const base = (f.store !== "ALL" && lu.by_store[f.store])
        ? lu.by_store[f.store]
        : (f.city !== "ALL" && lu.by_city[f.city])
          ? lu.by_city[f.city]
          : (f.group !== "ALL" && lu.by_group[f.group])
            ? lu.by_group[f.group]
            : lu.ALL;
      const isSingleWeek = f.week !== "ALL" && f.week !== "POST" && Number(f.week) >= 9;
      return {
        isNA: false,
        pct: base.pct,
        note: isSingleWeek
          ? `${fmtInt(base.rep)} / ${fmtInt(base.cust)} · within W${f.week} only (note: W9–W16 pool shown)`
          : `${fmtInt(base.rep)} / ${fmtInt(base.cust)} night cust (W9–W16)`,
      };
    }

    function summarize(rows, storeCost, afterRef = false) {
      const orders = rows.reduce((s, r) => s + r.orders, 0);
      const gmv = rows.reduce((s, r) => s + r.gmv, 0);
      const ref = rows.reduce((s, r) => s + r.refunded_gmv, 0);
      const baseNetRev = rows.reduce((s, r) => s + r.net_revenue, 0);
      const netRev = afterRef ? (baseNetRev - 0.22 * ref) : baseNetRev;
      const rider = rows.reduce((s, r) => s + r.rider_cost, 0);
      const pkg = rows.reduce((s, r) => s + r.packaging_cost, 0);
      const onTime = rows.reduce((s, r) => s + r.on_time_orders, 0);
      const cm = netRev - rider - pkg - storeCost;
      return {
        orders,
        gmv,
        netGmv: gmv - ref,
        ref,
        aov: orders ? gmv / orders : 0,
        netRevPerOrd: orders ? netRev / orders : 0,
        cmPerOrd: orders ? cm / orders : 0,
        cmTotal: cm,
        onTimePct: orders ? (100 * onTime / orders) : 0,
        refundPct: gmv ? (100 * ref / gmv) : 0,
      };
    }

    function renderOverview() {
      const f = getFilters();
      const rows = filterCube(f);
      const sc = storeCostFor(f);
      const sum = summarize(rows, sc, f.afterRef);
      const rep = repeatRateFor(f);

      const scope = `${f.city === "ALL" ? "All 4 cities" : f.city} · ${f.band === "ALL" ? "All hours" : f.band} · ${f.week === "POST" ? "Weeks 9–16" : (f.week === "PRE" ? "Weeks 1–8" : (f.week === "ALL" ? "Weeks 1–16" : "Week " + f.week))}${f.group !== "ALL" ? " · " + f.group : ""}`;
      document.getElementById("insightBanner").innerHTML =
        `<strong>Live View (${scope}):</strong> <strong>${fmtInt(sum.orders)}</strong> delivered orders generating <strong>${fmtINR0(sum.netGmv)}</strong> net GMV, <strong>${fmtINR(sum.cmPerOrd)}/order</strong> contribution margin (${f.afterRef ? "after refund deduction" : "per cost_sheet.json"}), and <strong>${fmtPct(sum.onTimePct)}</strong> on-time delivery.`;

      const storeNote = f.group !== "ALL" && sc > 0
        ? `Alloc. by night-order share (${fmtINR0(sc)})`
        : (sc > 0 ? `Incl. ${fmtINR0(sc)} store cost` : "No night store cost in filter");
      const kpis = [
        { label: "Delivered Orders", value: fmtInt(sum.orders), note: `${fmtINR0(sum.netGmv)} net GMV` },
        { label: "Gross GMV", value: fmtINR0(sum.gmv), note: `Refund rate ${fmtPct(sum.refundPct)}` },
        { label: "AOV (GMV / Order)", value: fmtINR(sum.aov), note: `Net rev ${fmtINR(sum.netRevPerOrd)}/ord` },
        { label: "Margin / Order (CM)", value: fmtINR(sum.cmPerOrd), cls: sum.cmPerOrd >= 0 ? "pos" : "neg", note: storeNote },
        { label: "Night repeat rate", value: rep.isNA ? "N/A" : fmtPct(rep.pct), note: rep.note },
        { label: "On-Time %", value: fmtPct(sum.onTimePct), note: "Delivered ≤ promised mins" },
      ];
      document.getElementById("kpiRow").innerHTML = kpis.map(k =>
        `<div class="kpi"><div class="label">${k.label}</div><div class="value ${k.cls || ""}">${k.value}</div><div class="note">${k.note}</div></div>`
      ).join("");

      // Weekly trend chart
      const metric = document.getElementById("trendMetric").value;
      const wkRows = new Map();
      DATA.weeks.forEach(w => { if (weekMatches(w, f.week)) wkRows.set(w, []); });
      rows.forEach(r => wkRows.get(r.week_num)?.push(r));
      const entries = Array.from(wkRows.entries()).sort((a, b) => a[0] - b[0]).map(([wk, rs]) => {
        const s = summarize(rs, storeCostFor(f, null, null, wk), f.afterRef);
        return { wk, val: s[metric] };
      });
      renderWeeklyChart(entries, metric);

      // City CM chart
      const cityStats = DATA.cities.map(c => ({
        city: c,
        ...summarize(rows.filter(r => r.city === c), storeCostFor(f, c, null, null), f.afterRef)
      }));
      renderCityCMChart(cityStats);

      // Drill table
      const labelMap = { city: "City", store_id: "Store", hour_band: "Hour Band", week_num: "Week", experiment_group: "Experiment Group" };
      document.getElementById("dimHeader").textContent = labelMap[drillDim];
      const groups = new Map();
      rows.forEach(r => {
        const k = r[drillDim];
        if (!groups.has(k)) groups.set(k, []);
        groups.get(k).push(r);
      });
      const keys = Array.from(groups.keys()).sort((a, b) =>
        drillDim === "week_num" ? Number(a) - Number(b) : String(a).localeCompare(String(b))
      );
      lastTableRows = keys.map(k => {
        let scK = 0;
        if (drillDim === "city") scK = storeCostFor(f, k, null, null, null, null);
        else if (drillDim === "store_id") scK = storeCostFor(f, null, null, null, k, null);
        else if (drillDim === "hour_band") scK = storeCostFor(f, null, k, null, null, null);
        else if (drillDim === "week_num") scK = storeCostFor(f, null, null, k, null, null);
        else if (drillDim === "experiment_group") scK = storeCostFor(f, null, null, null, null, k);
        const s = summarize(groups.get(k), scK, f.afterRef);
        return { key: String(k), disp: drillDim === "week_num" ? `Week ${k}` : k, ...s };
      });
      const tbody = document.querySelector("#drillTable tbody");
      tbody.innerHTML = lastTableRows.map(r => `
        <tr class="drill" data-val="${r.key}">
          <td><strong>${r.disp}</strong></td>
          <td>${fmtInt(r.orders)}</td>
          <td>${fmtINR0(r.gmv)}</td>
          <td>${fmtINR0(r.netGmv)}</td>
          <td>${fmtINR(r.aov)}</td>
          <td>${fmtINR(r.netRevPerOrd)}</td>
          <td><span class="badge ${r.cmPerOrd >= 0 ? "pos" : "neg"}">${fmtINR(r.cmPerOrd)}</span></td>
          <td class="${r.cmTotal >= 0 ? "pos" : "neg"}">${fmtINR0(r.cmTotal)}</td>
          <td>${fmtPct(r.onTimePct)}</td>
          <td>${fmtPct(r.refundPct)}</td>
        </tr>
      `).join("");
      tbody.querySelectorAll("tr.drill").forEach(tr => {
        tr.addEventListener("click", () => {
          const val = tr.dataset.val;
          if (drillDim === "city") {
            document.getElementById("fCity").value = val;
            refreshStoreOptions();
          } else if (drillDim === "store_id") document.getElementById("fStore").value = val;
          else if (drillDim === "hour_band") document.getElementById("fBand").value = val;
          else if (drillDim === "week_num") document.getElementById("fWeek").value = val;
          else if (drillDim === "experiment_group") document.getElementById("fGroup").value = val;
          renderOverview();
        });
      });
    }

    function renderWeeklyChart(entries, metric) {
      const svg = document.getElementById("chartWeekly");
      if (!entries.length) { svg.innerHTML = ""; return; }
      const vals = entries.map(e => e.val);
      const minV = Math.min(0, ...vals);
      const maxV = Math.max(...vals, 1);
      const range = maxV - minV || 1;
      const W = 640, H = 250, padL = 62, padR = 14, padT = 18, padB = 34;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const zeroY = padT + plotH - ((0 - minV) / range) * plotH;
      const step = plotW / entries.length;
      const barW = Math.max(8, step * 0.66);
      const fmtTick = (v) => metric === "orders" ? fmtInt(v) : (metric === "gmv" ? fmtINR0(v) : (metric === "onTimePct" ? v.toFixed(0) + "%" : "₹" + v.toFixed(0)));
      let out = "";
      for (let i = 0; i <= 4; i++) {
        const v = minV + (i / 4) * range;
        const y = padT + plotH - (i / 4) * plotH;
        out += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e2e8f0" />`;
        out += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="10" fill="#64748b">${fmtTick(v)}</text>`;
      }
      out += `<line x1="${padL}" y1="${zeroY}" x2="${W - padR}" y2="${zeroY}" stroke="#475569" stroke-width="1" />`;
      entries.forEach((e, idx) => {
        const x = padL + idx * step + (step - barW) / 2;
        const vy = padT + plotH - ((e.val - minV) / range) * plotH;
        const y = Math.min(vy, zeroY);
        const h = Math.max(1.5, Math.abs(vy - zeroY));
        const fill = metric === "cmPerOrd" ? (e.val >= 0 ? "#059669" : "#dc2626") : (e.wk >= 9 ? "#4f46e5" : "#94a3b8");
        out += `<rect x="${x}" y="${y}" width="${barW}" height="${h}" rx="3" fill="${fill}" style="cursor:pointer" data-week="${e.wk}"><title>Week ${e.wk}: ${fmtTick(e.val)}</title></rect>`;
        out += `<text x="${x + barW / 2}" y="${H - 12}" text-anchor="middle" font-size="10" fill="#64748b">W${e.wk}</text>`;
      });
      svg.innerHTML = out;
      svg.querySelectorAll("rect").forEach(r => r.addEventListener("click", () => {
        document.getElementById("fWeek").value = r.dataset.week;
        renderOverview();
      }));
    }

    function renderCityCMChart(stats) {
      const svg = document.getElementById("chartCityCM");
      const maxAbs = Math.max(...stats.map(s => Math.abs(s.cmPerOrd)), 10);
      const W = 460, H = 250, padL = 90, padR = 60, padT = 18, padB = 24;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const zeroX = padL + plotW / 2;
      const rowH = plotH / stats.length;
      let out = `<line x1="${zeroX}" y1="${padT}" x2="${zeroX}" y2="${H - padB}" stroke="#475569" stroke-width="1.2" />`;
      stats.forEach((s, i) => {
        const cy = padT + i * rowH + rowH / 2;
        const barH = Math.min(28, rowH * 0.56);
        const w = (Math.abs(s.cmPerOrd) / maxAbs) * (plotW / 2 - 4);
        const x = s.cmPerOrd >= 0 ? zeroX : zeroX - w;
        const color = s.cmPerOrd >= 0 ? "#059669" : "#dc2626";
        out += `<text x="${padL - 8}" y="${cy + 4}" text-anchor="end" font-size="12" fill="#18202c">${s.city}</text>`;
        out += `<rect x="${x}" y="${cy - barH / 2}" width="${Math.max(1.5, w)}" height="${barH}" rx="3" fill="${color}" style="cursor:pointer" data-city="${s.city}"><title>${s.city}: ${fmtINR(s.cmPerOrd)}/order</title></rect>`;
        out += `<text x="${s.cmPerOrd >= 0 ? x + w + 5 : x - 5}" y="${cy + 4}" text-anchor="${s.cmPerOrd >= 0 ? "start" : "end"}" font-size="11" font-weight="600" fill="${color}">${fmtINR(s.cmPerOrd)}</text>`;
      });
      svg.innerHTML = out;
      svg.querySelectorAll("rect").forEach(r => r.addEventListener("click", () => {
        document.getElementById("fCity").value = r.dataset.city;
        renderOverview();
      }));
    }

    // Export CSV
    document.getElementById("btnExportCSV").addEventListener("click", () => {
      const headers = [drillDim, "orders", "gross_gmv", "net_gmv", "aov", "net_rev_per_order", "cm_per_order", "total_cm", "on_time_pct", "refund_pct"];
      const csv = [headers.join(","), ...lastTableRows.map(r => [
        r.key, r.orders, r.gmv.toFixed(2), r.netGmv.toFixed(2), r.aov.toFixed(2),
        r.netRevPerOrd.toFixed(2), r.cmPerOrd.toFixed(2), r.cmTotal.toFixed(2),
        r.onTimePct.toFixed(2), r.refundPct.toFixed(2)
      ].join(","))].join("\\n");
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `zippto_${drillDim}_export.csv`;
      a.click();
    });

    // UNIT ECONOMICS PAGE
    function renderWaterfall() {
      const city = document.getElementById("wfCity").value;
      const src = city === "ALL"
        ? DATA.m2.by_hour_band.find(r => r.hour_band === "00-03 Night")
        : DATA.m2.by_hour_band_city.find(r => r.hour_band === "00-03 Night" && r.city === city);
      const steps = [
        { label: "Net Rev", val: src.avg_net_rev, type: "total" },
        { label: "Rider", val: -src.avg_rider, type: "step" },
        { label: "Pkg", val: -src.avg_pkg, type: "step" },
        { label: "Store Cost", val: -src.avg_store_cost, type: "step" },
        { label: "CM / Ord", val: src.cm_per_order, type: "end" },
      ];
      let running = 0;
      const bars = steps.map(s => {
        if (s.type === "total") { running = s.val; return { ...s, from: 0, to: s.val }; }
        if (s.type === "end") return { ...s, from: 0, to: s.val };
        const from = running;
        running += s.val;
        return { ...s, from, to: running };
      });
      const minV = Math.min(0, ...bars.flatMap(b => [b.from, b.to])) - 10;
      const maxV = Math.max(...bars.flatMap(b => [b.from, b.to])) + 15;
      const range = maxV - minV;
      const W = 560, H = 275, padL = 52, padR = 16, padT = 22, padB = 36;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const toY = (v) => padT + plotH - ((v - minV) / range) * plotH;
      const stepW = plotW / bars.length;
      const bw = stepW * 0.62;
      let out = `<line x1="${padL}" y1="${toY(0)}" x2="${W - padR}" y2="${toY(0)}" stroke="#475569" stroke-width="1.2" />`;
      bars.forEach((b, i) => {
        const x = padL + i * stepW + (stepW - bw) / 2;
        const y1 = toY(Math.max(b.from, b.to));
        const y2 = toY(Math.min(b.from, b.to));
        const fill = b.type === "total" ? "#4f46e5" : (b.type === "end" ? (b.val >= 0 ? "#059669" : "#dc2626") : "#ef4444");
        out += `<rect x="${x}" y="${y1}" width="${bw}" height="${Math.max(2, y2 - y1)}" rx="3" fill="${fill}" />`;
        out += `<text x="${x + bw / 2}" y="${b.val >= 0 ? y1 - 6 : y2 + 13}" text-anchor="middle" font-size="11" font-weight="600" fill="${fill}">${b.val >= 0 ? "₹" + b.val.toFixed(1) : "-₹" + Math.abs(b.val).toFixed(1)}</text>`;
        out += `<text x="${x + bw / 2}" y="${H - 12}" text-anchor="middle" font-size="11" fill="#334155">${b.label}</text>`;
      });
      document.getElementById("chartWaterfall").innerHTML = out;
    }

    function renderBreakeven() {
      const rows = DATA.m2.night_var_vs_fixed.map(r => ({
        city: r.city,
        actual: r.orders / 224,
        breakeven: (2300 / r.var_cm_per_order),
      })).sort((a, b) => b.actual - a.actual);
      const maxV = Math.max(...rows.flatMap(r => [r.actual, r.breakeven])) * 1.15;
      const W = 560, H = 275, padL = 90, padR = 54, padT = 22, padB = 34;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const rowH = plotH / rows.length;
      let out = "";
      rows.forEach((r, i) => {
        const cy = padT + i * rowH + rowH / 2;
        const wa = (r.actual / maxV) * plotW;
        const wb = (r.breakeven / maxV) * plotW;
        out += `<text x="${padL - 8}" y="${cy + 4}" text-anchor="end" font-size="12" fill="#18202c">${r.city}</text>`;
        out += `<rect x="${padL}" y="${cy - 14}" width="${wa}" height="24" rx="3" fill="${r.actual >= r.breakeven ? "#059669" : "#4f46e5"}" />`;
        out += `<line x1="${padL + wb}" y1="${cy - 19}" x2="${padL + wb}" y2="${cy + 15}" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="4,2" />`;
        out += `<text x="${padL + Math.max(wa, wb) + 6}" y="${cy + 2}" font-size="11" fill="#334155">${r.actual.toFixed(1)} / ${r.breakeven.toFixed(1)}</text>`;
      });
      out += `<text x="${padL}" y="${H - 8}" font-size="10.5" fill="#64748b">Bars = actual orders/store-night · Dashed red line = break-even orders/store-night</text>`;
      document.getElementById("chartBreakeven").innerHTML = out;
    }

    function renderUETable() {
      document.querySelector("#ueTable tbody").innerHTML = DATA.m2.by_hour_band_city.map(r => `
        <tr>
          <td><strong>${r.hour_band}</strong></td>
          <td style="text-align:left">${r.city}</td>
          <td>${fmtInt(r.orders)}</td>
          <td>${fmtINR(r.avg_gmv)}</td>
          <td>${fmtINR(r.avg_net_rev)}</td>
          <td>${fmtINR(r.avg_rider)}</td>
          <td>${fmtINR(r.avg_pkg)}</td>
          <td>${fmtINR(r.avg_store_cost)}</td>
          <td><span class="badge ${r.cm_per_order >= 0 ? "pos" : "neg"}">${fmtINR(r.cm_per_order)}</span></td>
          <td class="${r.total_cm >= 0 ? "pos" : "neg"}">${fmtINR0(r.total_cm)}</td>
        </tr>
      `).join("");
    }

    // EXPERIMENT PAGE
    function renderExperiment() {
      const srm = DATA.m4.srm;
      const eff = DATA.m4.effects;
      document.getElementById("expKpis").innerHTML = [
        { label: "SRM Split Check (50/50)", value: `${srm.fd_share_pct}% / ${(100 - srm.fd_share_pct).toFixed(2)}%`, cls: "pos", note: `p = ${srm.p_value} (PASS)` },
        { label: "Conversion Lift", value: `+${eff.conversion_any_night_order.lift_pct.toFixed(2)}%`, note: `p = ${eff.conversion_any_night_order.p.toFixed(4)} (NS)` },
        { label: "Frequency Lift (Overall)", value: `+${eff.frequency_orders_per_assigned_user.lift_pct.toFixed(2)}%`, cls: "pos", note: `Decays to −0.03% by W16` },
        { label: "AOV Lift", value: `+${eff.aov_gmv_per_night_order.lift_pct.toFixed(2)}%`, note: `p = ${eff.aov_gmv_per_night_order.p.toFixed(4)} (NS)` },
        { label: "Var CM / Order", value: `${fmtINR(eff.var_cm_per_night_order.diff)}`, cls: "neg", note: `${eff.var_cm_per_night_order.lift_pct.toFixed(2)}% vs control` },
        { label: "Var CM / Assigned User", value: `${fmtINR(eff.var_cm_per_assigned_user.diff)}`, cls: "neg", note: `${eff.var_cm_per_assigned_user.lift_pct.toFixed(2)}% vs control` },
      ].map(k => `<div class="kpi"><div class="label">${k.label}</div><div class="value ${k.cls || ""}">${k.value}</div><div class="note">${k.note}</div></div>`).join("");

      // Novelty line chart
      const nov = DATA.m4.novelty_weekly;
      const svg = document.getElementById("chartNovelty");
      const W = 640, H = 260, padL = 52, padR = 24, padT = 22, padB = 34;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const minV = -5, maxV = 42, range = maxV - minV;
      const toX = (i) => padL + (i / (nov.length - 1)) * plotW;
      const toY = (v) => padT + plotH - ((v - minV) / range) * plotH;
      let out = "";
      [0, 10, 20, 30, 40].forEach(t => {
        out += `<line x1="${padL}" y1="${toY(t)}" x2="${W - padR}" y2="${toY(t)}" stroke="${t === 0 ? "#475569" : "#e2e8f0"}" stroke-width="${t === 0 ? 1.4 : 1}" />`;
        out += `<text x="${padL - 8}" y="${toY(t) + 4}" text-anchor="end" font-size="10" fill="#64748b">${t}%</text>`;
      });
      const pts = nov.map((d, i) => `${toX(i)},${toY(d.lift_pct)}`).join(" ");
      out += `<polyline fill="none" stroke="#4f46e5" stroke-width="2.5" points="${pts}" />`;
      nov.forEach((d, i) => {
        const sig = d.p_value < 0.05;
        out += `<circle cx="${toX(i)}" cy="${toY(d.lift_pct)}" r="5" fill="${sig ? "#4f46e5" : "#dc2626"}"><title>W${d.week}: ${d.lift_pct}% (p=${d.p_value})</title></circle>`;
        out += `<text x="${toX(i)}" y="${toY(d.lift_pct) - 10}" text-anchor="middle" font-size="10.5" font-weight="600" fill="${sig ? "#1e1b4b" : "#991b1b"}">${d.lift_pct > 0 ? "+" : ""}${d.lift_pct}%</text>`;
        out += `<text x="${toX(i)}" y="${H - 12}" text-anchor="middle" font-size="10.5" fill="#64748b">W${d.week}</text>`;
      });
      svg.innerHTML = out;

      // SRM table
      document.querySelector("#srmTable tbody").innerHTML = srm.city_table.map(r => `
        <tr><td>${r.city}</td><td>${fmtInt(r.free_delivery)}</td><td>${fmtInt(r.control)}</td><td>${r.fd_share_pct.toFixed(2)}%</td></tr>
      `).join("");
      const pb = DATA.m4.pre_balance;
      document.getElementById("balanceNotes").innerHTML =
        `City χ² (df=3) = <strong>${srm.city_chi2}</strong><br>` +
        `Pre-launch orders/user: ${pb.pre_orders.treat.toFixed(3)} vs ${pb.pre_orders.ctrl.toFixed(3)} (p = ${pb.pre_orders.p.toFixed(3)})<br>` +
        `Pre-launch GMV/user: ${fmtINR(pb.pre_gmv.treat)} vs ${fmtINR(pb.pre_gmv.ctrl)} (p = ${pb.pre_gmv.p.toFixed(3)})`;

      // Effects table
      const labels = {
        conversion_any_night_order: "Conversion (any night order)",
        frequency_orders_per_assigned_user: "Frequency (orders / assigned user)",
        frequency_orders_per_converter: "Repeat frequency (orders / converter)",
        aov_gmv_per_night_order: "AOV (GMV / night order)",
        delivery_fee_per_night_order: "Delivery fee / night order",
        var_cm_per_night_order: "Variable CM / night order",
        var_cm_per_assigned_user: "Variable CM / assigned user",
        day_orders_per_assigned_user_check: "Day orders / user (cannibalisation)",
      };
      document.querySelector("#effectsTable tbody").innerHTML = Object.entries(eff).map(([k, v]) => {
        const isDet = k === "delivery_fee_per_night_order";
        const sig = isDet || v.p < 0.05;
        const badgeCls = !sig ? "neutral" : (v.diff >= 0 ? "pos" : "neg");
        const badgeTxt = !sig ? "Not sig." : (isDet ? "Exact (design)" : (v.diff >= 0 ? "Sig. +" : "Sig. −"));
        return `<tr>
          <td><strong>${labels[k] || k}</strong></td>
          <td>${v.treat.toFixed(4)}</td>
          <td>${v.ctrl.toFixed(4)}</td>
          <td>${v.diff >= 0 ? "+" : ""}${v.diff.toFixed(4)}</td>
          <td>${v.lift_pct >= 0 ? "+" : ""}${v.lift_pct.toFixed(2)}%</td>
          <td>${isDet ? "deterministic" : `[${v.ci_lo.toFixed(3)}, ${v.ci_hi.toFixed(3)}]`}</td>
          <td>${isDet ? "exact" : (v.p < 0.0001 ? "<0.0001" : v.p.toFixed(4))}</td>
          <td><span class="badge ${badgeCls}">${badgeTxt}</span></td>
        </tr>`;
      }).join("");
    }

    // DATA QUALITY PAGE
    function renderQuality() {
      const a = Object.fromEntries(DATA.audit.map(r => [r.metric, r.value]));
      const stages = [
        { label: "Raw orders.csv", val: a.raw_orders, color: "#64748b" },
        { label: "After deduplication (−3,702)", val: a.orders_after_dedup, color: "#4f46e5" },
        { label: "After removing test rows (−900)", val: a.orders_after_dedup - a.test_rows_removed_after_dedup, color: "#0ea5e9" },
        { label: "After separating refunds (−10,005)", val: a.orders_after_dedup - a.test_rows_removed_after_dedup - a.refund_rows_separated_after_dedup, color: "#f59e0b" },
        { label: "Clean delivered orders (−8,661 canc.)", val: a.clean_delivered_orders, color: "#059669" },
      ];
      document.getElementById("dqFunnel").innerHTML = stages.map(s => `
        <div class="funnel-row">
          <div>${s.label}</div>
          <div class="funnel-bar-bg"><div class="funnel-bar" style="width:${(100 * s.val / a.raw_orders).toFixed(1)}%;background:${s.color};"></div></div>
          <div style="text-align:right;font-weight:700;">${fmtInt(s.val)}</div>
        </div>
      `).join("");

      document.querySelector("#dqTable tbody").innerHTML = DATA.audit.map(r =>
        `<tr><td>${r.metric}</td><td><strong>${fmtInt(r.value)}</strong></td></tr>`
      ).join("");
    }

    // Event bindings
    document.getElementById("fCity").addEventListener("change", () => {
      refreshStoreOptions();
      renderOverview();
    });
    ["fStore", "fBand", "fWeek", "fGroup", "fAfterRef", "trendMetric"].forEach(id =>
      document.getElementById(id).addEventListener("change", renderOverview)
    );
    document.getElementById("btnReset").addEventListener("click", () => {
      document.getElementById("fCity").value = "ALL";
      refreshStoreOptions();
      document.getElementById("fStore").value = "ALL";
      document.getElementById("fBand").value = "ALL";
      document.getElementById("fWeek").value = "POST";
      document.getElementById("fGroup").value = "ALL";
      document.getElementById("fAfterRef").checked = false;
      renderOverview();
    });
    document.querySelectorAll(".pill").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".pill").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        drillDim = btn.dataset.dim;
        renderOverview();
      });
    });
    document.getElementById("wfCity").addEventListener("change", renderWaterfall);

    // Initial render
    renderOverview();
    renderWaterfall();
    renderBreakeven();
    renderUETable();
    renderExperiment();
    renderQuality();
  </script>
</body>
</html>
"""
    out = html.replace("__DATA_JSON__", embedded_json)
    out_path = DASH_DIR / "index.html"
    out_path.write_text(out, encoding="utf-8")
    print(f"Built upgraded dashboard: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
