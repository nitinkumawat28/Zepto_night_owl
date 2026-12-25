"""
build_report_pdf.py - Compiles the consolidated submission report (M1-M7)
into reports/Zippto_Night_Owl_Report.html and exports a print-ready PDF at
reports/Zippto_Night_Owl_Report.pdf using headless Edge or Chrome.
"""

from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"

SECTIONS = [
    ("1. CFO Memo (1 Page) — M6", "cfo_memo.md"),
    ("2. Data Quality Report — M1", "data_quality.md"),
    ("3. Unit Economics (Hour Band × City) — M2", "unit_economics.md"),
    ("4. Answers to the 12 Business Questions — M3", "answers.md"),
    ("5. Experiment Readout & Novelty Check — M4", "experiment_readout.md"),
    ("6. AI Judgment & Verification Log — M7", "ai_log.md"),
    ("7. Bonus: Day Behavior, 4-Week Forecast & Ask the Data Chat", "bonus_analysis.md"),
]


def inline_md(text: str) -> str:
    esc = html.escape(text)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)
    esc = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", esc)
    return esc


def md_to_html(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    in_table = False
    in_list = False
    in_quote = False

    def close_blocks() -> None:
        nonlocal in_table, in_list, in_quote
        if in_table:
            out.append("</tbody></table>")
            in_table = False
        if in_list:
            out.append("</ul>")
            in_list = False
        if in_quote:
            out.append("</blockquote>")
            in_quote = False

    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()

        if not s or s == "---":
            close_blocks()
            i += 1
            continue

        if s.startswith("# "):
            close_blocks()
            out.append(f"<h2>{inline_md(s[2:])}</h2>")
        elif s.startswith("## "):
            close_blocks()
            out.append(f"<h3>{inline_md(s[3:])}</h3>")
        elif s.startswith("### "):
            close_blocks()
            out.append(f"<h4>{inline_md(s[4:])}</h4>")
        elif s.startswith("> "):
            if not in_quote:
                close_blocks()
                out.append("<blockquote>")
                in_quote = True
            out.append(f"<p>{inline_md(s[2:])}</p>")
        elif s.startswith("|") and s.endswith("|"):
            # Skip separator row
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c) for c in cells):
                i += 1
                continue
            if not in_table:
                close_blocks()
                out.append("<table><thead><tr>" + "".join(f"<th>{inline_md(c).replace('&lt;br&gt;', '<br>')}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
            else:
                out.append("<tr>" + "".join(f"<td>{inline_md(c).replace('&lt;br&gt;', '<br>')}</td>" for c in cells) + "</tr>")
        elif re.match(r"^[-*]\s+", s) or re.match(r"^\d+\.\s+", s):
            if not in_list:
                close_blocks()
                out.append("<ul>")
                in_list = True
            content = re.sub(r"^([-*]|\d+\.)\s+", "", s)
            out.append(f"<li>{inline_md(content)}</li>")
        else:
            close_blocks()
            out.append(f"<p>{inline_md(s)}</p>")
        i += 1

    close_blocks()
    return "\n".join(out)


def main() -> None:
    parts = [
        """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Zippto Night Owl — Submission Report</title>
<style>
  @page { size: A4; margin: 16mm 14mm; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #111827;
    font-size: 9.5pt;
    line-height: 1.42;
    margin: 0;
  }
  .cover {
    background: #0f172a;
    color: #f8fafc;
    padding: 48px 36px;
    border-radius: 10px;
    margin-bottom: 18px;
  }
  .cover h1 { margin: 0 0 10px; font-size: 26pt; }
  .cover p { margin: 5px 0; color: #cbd5e1; font-size: 11pt; }
  .cover a { color: #93c5fd; text-decoration: none; }
  .cover code { background: #334155; color: #f8fafc; }
  .cover-links {
    margin-top: 22px;
    padding: 14px 18px;
    background: #1e293b;
    border-radius: 8px;
    font-size: 9.8pt;
    line-height: 1.7;
  }
  .section { page-break-before: always; }
  .cfo-page { font-size: 8.6pt; line-height: 1.32; }
  .cfo-page h2 { font-size: 12pt; margin: 6px 0 3px; }
  .cfo-page h3 { font-size: 9.6pt; margin: 7px 0 3px; }
  .cfo-page p { margin: 3px 0; }
  .cfo-page ul { margin: 3px 0 5px 16px; }
  .cfo-page li { margin: 2px 0; }
  .cfo-page table { font-size: 7.9pt; margin: 5px 0; }
  .cfo-page th, .cfo-page td { padding: 3px 5px; }
  .section-banner {
    border-bottom: 2px solid #4f46e5;
    color: #312e81;
    font-size: 13pt;
    font-weight: 700;
    padding-bottom: 4px;
    margin: 0 0 12px;
  }
  h2 { font-size: 13pt; margin: 12px 0 6px; color: #0f172a; }
  h3 { font-size: 11pt; margin: 12px 0 5px; color: #1e293b; }
  h4 { font-size: 10pt; margin: 10px 0 4px; color: #334155; }
  p { margin: 5px 0; }
  ul { margin: 5px 0 8px 18px; padding: 0; }
  li { margin: 3px 0; }
  blockquote {
    border-left: 3px solid #4f46e5;
    background: #eef2ff;
    padding: 7px 12px;
    margin: 8px 0;
    border-radius: 4px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px;
    font-size: 8.3pt;
  }
  th, td {
    border: 1px solid #cbd5e1;
    padding: 4px 6px;
    text-align: left;
    vertical-align: top;
  }
  th { background: #f1f5f9; font-weight: 700; }
  code {
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 8.2pt;
    font-family: Consolas, monospace;
  }
</style>
</head>
<body>
<div class="cover">
  <h1>Zippto Night Owl — Data Analyst Case Report</h1>
  <p>India AI Open, Round 2 · Data Analyst (Build)</p>
  <p>Covers M1 Data Quality · M2 Unit Economics · M3 12 Business Questions · M4 Experiment Readout · M6 CFO Memo · M7 AI Judgment</p>
  <p style="margin-top:12px;font-size:9.5pt;color:#94a3b8;">Engine: DuckDB 2.0.1 + Python (pandas cross-check 27/27 passed) · Window: Aug 3 – Nov 22, 2026 IST (Night launched Sep 28, 2026)</p>
  <div class="cover-links">
    <strong>Project Links</strong><br>
    GitHub Repository (SQL &amp; code): <a href="https://github.com/nitinkumawat28/Zepto_night_owl">https://github.com/nitinkumawat28/Zepto_night_owl</a><br>
    Report PDF: <a href="https://github.com/nitinkumawat28/Zepto_night_owl/blob/main/reports/Zippto_Night_Owl_Report.pdf">https://github.com/nitinkumawat28/Zepto_night_owl/blob/main/reports/Zippto_Night_Owl_Report.pdf</a><br>
    Live Dashboard (Streamlit Cloud — main): <a href="https://zeptonightowl-s8btbrxpwpobw8n9rpfcak.streamlit.app/">https://zeptonightowl-s8btbrxpwpobw8n9rpfcak.streamlit.app/</a><br>
    Backup Dashboard (GitHub Pages): <a href="https://nitinkumawat28.github.io/Zepto_night_owl/">https://nitinkumawat28.github.io/Zepto_night_owl/</a><br>
    Interactive Dashboard (HTML in repo): <a href="https://github.com/nitinkumawat28/Zepto_night_owl/blob/main/dashboard/index.html">https://github.com/nitinkumawat28/Zepto_night_owl/blob/main/dashboard/index.html</a><br>
    Streamlit Dashboard Entrypoint: <code>app.py</code> (in repo root)
  </div>
</div>
"""
    ]

    for idx, (title, fname) in enumerate(SECTIONS):
        md_text = (REPORTS / fname).read_text(encoding="utf-8")
        cls = "section cfo-page" if fname == "cfo_memo.md" else "section"
        parts.append(f'<div class="{cls}"><div class="section-banner">{html.escape(title)}</div>{md_to_html(md_text)}</div>')

    parts.append("</body></html>")
    html_out = REPORTS / "Zippto_Night_Owl_Report.html"
    pdf_out = REPORTS / "Zippto_Night_Owl_Report.pdf"
    html_out.write_text("\n".join(parts), encoding="utf-8")

    browsers = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ]
    browser = next((b for b in browsers if b.exists()), None)
    if browser is None:
        raise RuntimeError("Neither Edge nor Chrome found for PDF export.")

    cmd = [
        str(browser),
        "--headless",
        "--disable-gpu",
        f"--print-to-pdf={pdf_out}",
        "--no-pdf-header-footer",
        html_out.as_uri(),
    ]
    subprocess.run(cmd, check=True)
    print(f"Generated PDF report: {pdf_out} ({pdf_out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
