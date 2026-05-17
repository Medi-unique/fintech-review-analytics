#!/usr/bin/env python3
"""Generate final_report.pdf from markdown using fpdf2."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
REPORT_MD = ROOT / "reports" / "final_report.md"
OUTPUT_PDF = ROOT / "reports" / "final_report.pdf"


class ReportPDF(FPDF):
    def header(self) -> None:
        self.set_font("Helvetica", "I", 9)
        self.cell(0, 8, "Omega Consultancy - Fintech Review Analytics", align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


def _sanitize(text: str) -> str:
    """Replace unicode chars unsupported by core Helvetica fonts."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u2192": "->",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _write(pdf: ReportPDF, text: str, h: float = 6, bold: bool = False) -> None:
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B" if bold else "", 10)
    pdf.multi_cell(pdf.epw, h, text)


def render_markdown(pdf: ReportPDF, md_text: str) -> None:
    lines = md_text.splitlines()
    in_table = False
    table_rows: list[list[str]] = []

    for line in lines:
        line = _sanitize(line.rstrip())
        line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
        if not line:
            if in_table and table_rows:
                _render_table(pdf, table_rows)
                table_rows = []
                in_table = False
            pdf.ln(3)
            continue

        if line.startswith("|") and "|" in line[1:]:
            if re.match(r"^\|[-:\s|]+\|$", line):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            table_rows.append(cells)
            in_table = True
            continue

        if in_table and table_rows:
            _render_table(pdf, table_rows)
            table_rows = []
            in_table = False

        if line.startswith("# "):
            pdf.set_font("Helvetica", "B", 16)
            _write(pdf, line[2:], h=9, bold=True)
            pdf.ln(2)
        elif line.startswith("## "):
            pdf.set_font("Helvetica", "B", 13)
            _write(pdf, line[3:], h=8, bold=True)
            pdf.ln(1)
        elif line.startswith("### "):
            pdf.set_font("Helvetica", "B", 11)
            _write(pdf, line[4:], h=7, bold=True)
        elif line.startswith("```"):
            continue
        elif line.startswith("- "):
            bullet = line[2:]
            _write(pdf, f"- {bullet}")
        elif line.startswith("!["):
            continue
        elif line.startswith("---"):
            pdf.ln(2)
            pdf.set_draw_color(200, 200, 200)
            pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
            pdf.ln(4)
        else:
            if len(line) > 120:
                line = line[:117] + "..."
            _write(pdf, line)

    if in_table and table_rows:
        _render_table(pdf, table_rows)


def _render_table(pdf: ReportPDF, rows: list[list[str]]) -> None:
    if not rows:
        return
    col_count = len(rows[0])
    width = (pdf.w - 20) / col_count
    pdf.set_font("Helvetica", "B", 9)
    for i, cell in enumerate(rows[0]):
        pdf.cell(width, 7, cell[:28], border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for row in rows[1:]:
        for cell in row:
            pdf.cell(width, 7, cell[:28], border=1)
        pdf.ln()
    pdf.ln(2)


def main() -> None:
    if not REPORT_MD.exists():
        print(f"Missing {REPORT_MD}")
        sys.exit(1)

    md = REPORT_MD.read_text(encoding="utf-8")
    pdf = ReportPDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    render_markdown(pdf, md)
    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUTPUT_PDF))
    print(f"Wrote {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
