# Zippto Night Owl — Data Analyst Case Submission

India AI Open, Round 2 — Data Analyst (Build).  
Engine: **DuckDB 2.0.1 + Python** (with independent `pandas` cross-check: **27/27 passed, 0 mismatches**).

---

## Submission Links (fill in after pushing to GitHub)

- **Public GitHub Repo (SQL & code):** `<PASTE_YOUR_GITHUB_REPO_URL>`
- **Public Report Doc (PDF in repo):** [reports/Zippto_Night_Owl_Report.pdf](reports/Zippto_Night_Owl_Report.pdf) *(becomes `https://github.com/<user>/<repo>/blob/main/reports/Zippto_Night_Owl_Report.pdf`)*
- **Live Dashboard Link (Streamlit Cloud):** `<PASTE_YOUR_STREAMLIT_APP_URL>` *(deploy `app.py` on https://share.streamlit.io)*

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

- **Decision:** End the night ₹0 delivery-fee waiver immediately; keep night delivery in Bengaluru & Mumbai and consolidate Gurugram & Hyderabad from 4 to 2 night-enabled stores each.
- **Unit economics (M2):** Night orders are **variable-margin positive (+₹48.71/order)** before fixed store overhead, but **−₹21.52/order fully loaded** (`−₹631,513` across 8 weeks) due to `₹2,060,800` in fixed night store cost (`16 stores × 56 nights × ₹2,300`).
- **Experiment (M4):** Randomisation passed cleanly (`SRM p = 0.3389`). No conversion lift (`p = 0.377`) or AOV lift (`p = 0.707`). The **+14.85%** headline frequency lift decayed from **+36.57% (W9)** to **−0.03% (W16, `p = 0.994`)** while reducing variable CM by **−₹12.48/assigned user (−30.96%)**.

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

## Publish Your Public Submission Links

1. Create a **public** GitHub repository and push this folder (`git init`, `git add .`, `git commit -m "Zippto Night Owl submission"`, `git remote add origin <URL>`, `git push -u origin main`).
   - `.gitignore` keeps all raw CSV/JSON files, `*.duckdb`, and `powerbi/data/*.csv` out of git.
2. Go to **https://share.streamlit.io** → **New app** → pick your public GitHub repo → Main file path: **`app.py`** → **Deploy**.
   - Copy the generated `https://...streamlit.app` URL as your **live dashboard link**.
3. Use `https://github.com/<user>/<repo>/blob/main/reports/Zippto_Night_Owl_Report.pdf` as your **public report doc link**.
