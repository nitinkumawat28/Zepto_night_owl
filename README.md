# Zippto Night Owl — Data Analyst Case Submission

India AI Open, Round 2 — Data Analyst (Build).  
Engine: **DuckDB 2.0.1 + Python** (with independent `pandas` cross-check: **27/27 passed, 0 mismatches**).

---

## Submission Links

- **Public GitHub Repo (SQL & code):** https://github.com/nitinkumawat28/Zepto_night_owl
- **Public Report Doc (PDF in repo):** https://github.com/nitinkumawat28/Zepto_night_owl/blob/main/reports/Zippto_Night_Owl_Report.pdf
- **Live Dashboard Link (Streamlit Cloud — main):** https://zeptonightowl-s8btbrxpwpobw8n9rpfcak.streamlit.app/
- **Backup Dashboard Link (GitHub Pages):** https://nitinkumawat28.github.io/Zepto_night_owl/

---

## Mandatory Requirements Map (M1–M7)

| Code | Requirement | File |
|---|---|---|
| **M1** | Data quality report (issues, fixes, before/after counts) | [reports/data_quality.md](reports/data_quality.md) |
| **M2** | Unit economics (hour band × city, break-even) | [reports/unit_economics.md](reports/unit_economics.md) |
| **M3** | The 12 business questions & SQL queries | [reports/answers.md](reports/answers.md) · [sql/](sql/) |
| **M4** | Experiment readout (SRM, CIs, p-values, novelty check) | [reports/experiment_readout.md](reports/experiment_readout.md) |
| **M5** | Interactive dashboard (Streamlit Cloud + offline HTML + Power BI kit) | [app.py](app.py) · [dashboard/index.html](dashboard/index.html) · [powerbi/](powerbi/) |
| **M6** | CFO memo (1 page: decision, 3 evidences, risks) | [reports/cfo_memo.md](reports/cfo_memo.md) |
| **M7** | AI judgment & verification log | [reports/ai_log.md](reports/ai_log.md) |
| **ALL** | Consolidated printable submission PDF | [reports/Zippto_Night_Owl_Report.pdf](reports/Zippto_Night_Owl_Report.pdf) |

---

## Key Headline Findings

- **Decision:** End the blanket ₹0 night delivery-fee waiver. Keep Bengaluru & Mumbai at 4 night stores each; consolidate Gurugram & Hyderabad (4 → 2) **only paired with restoring the ₹25 delivery fee** (halving stores alone leaves both slightly negative even at 100% order retention: `−₹7,780` and `−₹6,296`).
- **Unit economics (M2):** Night orders are **variable-margin positive (+₹48.71/order)** before fixed store overhead, but **−₹21.52/order fully loaded** (`−₹631,513` across 8 weeks) due to `₹2,060,800` in fixed night store cost (`16 stores × 56 nights × ₹2,300`).
- **Experiment (M4):** Randomisation passed cleanly (`SRM p = 0.3389`). No conversion lift (`p = 0.377`) or AOV lift (`p = 0.707`). Strong evidence of novelty decay: frequency lift fell from **+36.57% (W9)** and **+27.19% (W10)** to **+10–14% (W11–W14)**, turning statistically insignificant in **W15 (+7.47%, `p = 0.062`)** and flat in **W16 (−0.03%, `p = 0.994`)**, while reducing variable CM by **−₹12.48/assigned user (−30.96%)**.

---

## Bonus Analysis & Extensions

- **Do night users order more during the day too?** **No.** Night users (`n = 8,968`) averaged `3.4391` post-launch day orders/user vs `3.4373` for non-night users (`p = 0.9602`), and pre-launch controlled DiD was `−0.0530` (`p = 0.0889`). Details: [reports/bonus_analysis.md](reports/bonus_analysis.md).
- **4-week night demand forecast (W17–W20):** Linear trend on W9–W16 (`−51.61` orders/week) projects **`3,436`** (W17), **`3,384`** (W18), **`3,332`** (W19), and **`3,281`** (W20) night orders/week (trailing 4W avg `3,570`). Script: [build_bonus.py](build_bonus.py).
- **Ask the Data chat tab:** Built into [app.py](app.py) — zero-API-key Q&A grounded directly in `results.json`, `m2_m4_results.json`, and `bonus_analysis.json` (including Q01 delivered orders and city-specific Q07 night margins).

---

## Repository Structure

```text
├── app.py                              # Live Streamlit dashboard (deploy to Streamlit Cloud)
├── requirements.txt                    # Python dependencies for local run & Streamlit Cloud
├── run_all.py                          # Rebuilds zippto.duckdb, runs Q1–Q12, pandas cross-check
├── build_m2_m4_m5.py                   # Computes M2, M4, and dashboard/data.json
├── build_dashboard.py                  # Builds self-contained dashboard/index.html
├── build_report_pdf.py                 # Compiles reports/Zippto_Night_Owl_Report.pdf
├── export_powerbi_data.py              # Exports star-schema CSVs locally to powerbi/data/
├── sql/
│   ├── 01_cleaning.sql                 # Ingestion, UTC→IST, city fix, dedup, refund link
│   └── q01.sql .. q12.sql              # One reproducible SQL file per question
├── dashboard/
│   ├── data.json                       # Pre-aggregated cube (no raw rows committed)
│   └── index.html                      # Self-contained offline 4-tab HTML dashboard
├── powerbi/                            # Power BI theme, DAX measures & setup guide
└── reports/
    ├── Zippto_Night_Owl_Report.pdf     # Consolidated M1–M7 submission PDF
    ├── cfo_memo.md                     # M6: 1-page CFO memo
    ├── data_quality.md                 # M1: Data quality report
    ├── unit_economics.md               # M2: Unit economics
    ├── answers.md                      # M3: 12 question answer table
    ├── experiment_readout.md           # M4: Experiment & novelty readout
    ├── ai_log.md                       # M7: AI judgment log
    ├── results.json                    # Q1–Q12 & cross-check output
    └── m2_m4_results.json              # M2 & M4 structured output
```

---

## How to Reproduce Locally

*(Raw CSV/JSON files are excluded via `.gitignore`. Place them in the repo root to rerun from scratch.)*

```bash
pip install -r requirements.txt
python run_all.py           # Cleaning + Q01–Q12 + 27/27 pandas cross-check
python build_m2_m4_m5.py    # Unit economics + experiment stats + dashboard JSON
python build_dashboard.py   # Offline HTML dashboard
python build_report_pdf.py  # Consolidated PDF report
streamlit run app.py        # Launch Streamlit dashboard locally
```
