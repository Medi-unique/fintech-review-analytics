#!/usr/bin/env python3
"""Generate final_report.pdf from markdown using fpdf2 (with embedded figures)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"
REPORT_MD = REPORTS_DIR / "final_report.md"
OUTPUT_PDF = REPORTS_DIR / "final_report.pdf"

IMAGE_MD_PATTERN = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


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


def _resolve_image_path(src: str) -> Path | None:
    """Resolve markdown image path relative to reports/."""
    path = Path(src)
    if path.is_absolute() and path.exists():
        return path
    candidate = REPORTS_DIR / path
    if candidate.exists():
        return candidate
    candidate = ROOT / path
    if candidate.exists():
        return candidate
    return None


def _image_size_mm(img_path: Path, max_w: float, max_h: float) -> tuple[float, float]:
    """Return width/height in mm, preserving aspect ratio within bounds."""
    try:
        from PIL import Image

        with Image.open(img_path) as im:
            px_w, px_h = im.size
    except ImportError:
        # Fallback: width-only scaling when Pillow unavailable
        return max_w, max_h * 0.6
    except Exception:
        return max_w, max_h * 0.6

    w_mm = max_w
    h_mm = w_mm * (px_h / px_w)
    if h_mm > max_h:
        h_mm = max_h
        w_mm = h_mm * (px_w / px_h)
    return w_mm, h_mm


def _add_image(pdf: ReportPDF, img_path: Path, caption: str = "") -> None:
    """Embed PNG/JPEG scaled to fit page width and height with optional caption."""
    max_w = pdf.epw
    max_h = 120  # mm

    if not img_path.exists():
        _write(pdf, f"[Missing figure: {img_path.name}]")
        return

    try:
        w_mm, h_mm = _image_size_mm(img_path, max_w, max_h)
    except Exception as exc:
        _write(pdf, f"[Image unavailable: {img_path.name} ({exc})]")
        return

    needed = h_mm + (12 if caption else 4)
    if pdf.get_y() + needed > pdf.page_break_trigger:
        pdf.add_page()

    x = pdf.l_margin + (pdf.epw - w_mm) / 2
    pdf.image(str(img_path), x=x, w=w_mm, h=h_mm)
    pdf.set_y(pdf.get_y() + h_mm + 2)

    if caption:
        pdf.set_font("Helvetica", "I", 9)
        _write(pdf, caption)
        pdf.ln(2)


def _render_image_line(pdf: ReportPDF, line: str) -> bool:
    """If line is markdown image syntax, embed it and return True."""
    match = IMAGE_MD_PATTERN.match(line.strip())
    if not match:
        return False

    caption, src = match.group(1), match.group(2)
    img_path = _resolve_image_path(src)
    if img_path is None:
        _write(pdf, f"[Missing figure: {src}]")
        return True

    _add_image(pdf, img_path, caption=caption)
    return True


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

        if _render_image_line(pdf, line):
            if in_table and table_rows:
                _render_table(pdf, table_rows)
                table_rows = []
                in_table = False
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
    for cell in rows[0]:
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
