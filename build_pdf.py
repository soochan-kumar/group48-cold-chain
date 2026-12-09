"""Build the assignment PDF directly from report.md using ReportLab."""
from __future__ import annotations

import html
import re
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as ReportImage,
    KeepTogether,
    LongTable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "report.md"
OUTDIR = ROOT / "report"
OUTPUT = OUTDIR / "Group_48_A1_PhaseI_Report.pdf"
GREEN = colors.HexColor("#315C47")
PALE = colors.HexColor("#EEF4EF")
INK = colors.HexColor("#20382C")


def register_fonts():
    normal = Path("C:/Windows/Fonts/times.ttf")
    bold = Path("C:/Windows/Fonts/timesbd.ttf")
    italic = Path("C:/Windows/Fonts/timesi.ttf")
    bold_italic = Path("C:/Windows/Fonts/timesbi.ttf")
    if all(p.exists() for p in (normal, bold, italic, bold_italic)):
        pdfmetrics.registerFont(TTFont("ReportTimes", str(normal)))
        pdfmetrics.registerFont(TTFont("ReportTimes-Bold", str(bold)))
        pdfmetrics.registerFont(TTFont("ReportTimes-Italic", str(italic)))
        pdfmetrics.registerFont(TTFont("ReportTimes-BoldItalic", str(bold_italic)))
        pdfmetrics.registerFontFamily("ReportTimes", normal="ReportTimes", bold="ReportTimes-Bold",
                                      italic="ReportTimes-Italic", boldItalic="ReportTimes-BoldItalic")
        return "ReportTimes", "ReportTimes-Bold", "ReportTimes-Italic"
    return "Times-Roman", "Times-Bold", "Times-Italic"


FONT, BOLD_FONT, ITALIC_FONT = register_fonts()


def plain(text: str) -> str:
    return (text.replace("—", "-").replace("–", "-").replace("−", "-").replace("‑", "-")
            .replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
            .replace("→", "->").replace("←", "<-"))


def inline_markup(text: str) -> str:
    text = plain(text)
    # Markdown links are flattened to their visible labels in the PDF.
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    parts = text.split(chr(96))
    parts = [html.escape(part, quote=False) if i % 2 == 0 else
             f'<font name="Courier">{html.escape(part, quote=False)}</font>'
             for i, part in enumerate(parts)]
    text = "".join(parts)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    return text.replace("  ", " ")


def cell_paragraph(value: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(inline_markup(value.strip()), style)


def split_table_row(line: str) -> list[str]:
    return [part.strip() for part in line.strip().strip("|").split("|")]


def col_widths(count: int, available: float) -> list[float]:
    ratios = {
        2: [0.27, 0.73],
        3: [0.26, 0.55, 0.19],
        4: [0.07, 0.31, 0.39, 0.23],
        5: [0.2, 0.2, 0.2, 0.2, 0.2],
        6: [0.18, 0.18, 0.2, 0.16, 0.14, 0.14],
    }.get(count, [1 / count] * count)
    return [available * ratio for ratio in ratios]


def make_table(rows: list[list[str]], body_style: ParagraphStyle, header_style: ParagraphStyle,
               available: float):
    count = len(rows[0])
    headers = [value.strip().lower() for value in rows[0]]
    widths = col_widths(count, available)
    if count == 4 and "registration number" in headers:
        widths = [available * ratio for ratio in (0.08, 0.24, 0.38, 0.30)]
    elif count == 6 and headers[0] == "member":
        widths = [available * ratio for ratio in (0.10, 0.23, 0.25, 0.12, 0.19, 0.11)]
    elif count == 3 and "signature" in headers:
        widths = [available * ratio for ratio in (0.12, 0.66, 0.22)]
    data = [[cell_paragraph(value, header_style) for value in rows[0]]]
    for row in rows[1:]:
        if len(row) != count:
            row = (row + [""] * count)[:count]
        data.append([cell_paragraph(value, body_style) for value in row])
    row_heights = [None] + [0.62 * inch] * (len(data) - 1) if count == 3 and "signature" in headers else None
    tbl = LongTable(data, colWidths=widths, rowHeights=row_heights, repeatRows=1, hAlign="LEFT", splitByRow=1)
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D9D9D9")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for row_index in range(2, len(data), 2):
        commands.append(("BACKGROUND", (0, row_index), (-1, row_index), PALE))
    tbl.setStyle(TableStyle(commands))
    return tbl


def on_page(canvas, doc):
    canvas.saveState()
    page_w, page_h = letter
    canvas.setStrokeColor(colors.HexColor("#C8D2CC"))
    canvas.setLineWidth(0.5)
    if doc.page > 1:
        canvas.line(0.75 * inch, page_h - 0.55 * inch, page_w - 0.75 * inch, page_h - 0.55 * inch)
        canvas.setFont(FONT, 8)
        canvas.setFillColor(colors.HexColor("#526057"))
        canvas.drawRightString(page_w - 0.75 * inch, page_h - 0.42 * inch,
                               "BITS Pilani WILP  |  AIMLCZG521  |  Group 48")
    canvas.line(0.75 * inch, 0.55 * inch, page_w - 0.75 * inch, 0.55 * inch)
    canvas.setFont(FONT, 8)
    canvas.setFillColor(colors.HexColor("#526057"))
    canvas.drawCentredString(page_w / 2, 0.38 * inch, f"Phase I technical report  |  Page {doc.page}")
    canvas.restoreState()


def build():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    body = ParagraphStyle("ReportBody", parent=styles["BodyText"], fontName=FONT, fontSize=10.4,
                          leading=14.2, textColor=colors.HexColor("#222222"), spaceAfter=6)
    title = ParagraphStyle("ReportTitle", parent=body, fontName=BOLD_FONT, fontSize=20,
                           leading=25, alignment=TA_CENTER, textColor=INK, spaceAfter=18)
    meta = ParagraphStyle("Meta", parent=body, fontName=BOLD_FONT, fontSize=14,
                          leading=20, alignment=TA_CENTER, textColor=INK, spaceAfter=15)
    h1 = ParagraphStyle("ReportH1", parent=body, fontName=BOLD_FONT, fontSize=14.5,
                        leading=18, textColor=INK, spaceBefore=9, spaceAfter=6, keepWithNext=True)
    h2 = ParagraphStyle("ReportH2", parent=body, fontName=BOLD_FONT, fontSize=12,
                        leading=15, textColor=INK, spaceBefore=7, spaceAfter=4, keepWithNext=True)
    status = ParagraphStyle("Status", parent=body, fontName=ITALIC_FONT, fontSize=9.4,
                            leading=13, leftIndent=18, rightIndent=18, borderColor=colors.HexColor("#AD7A11"),
                            borderWidth=0.8, borderPadding=8, backColor=colors.HexColor("#FFF7E5"), spaceAfter=16)
    caption = ParagraphStyle("Caption", parent=body, fontName=ITALIC_FONT, fontSize=8.7,
                             leading=11, alignment=TA_CENTER, spaceAfter=10, keepWithNext=True)
    cell = ParagraphStyle("Cell", parent=body, fontName=FONT, fontSize=7.7, leading=9.8, spaceAfter=0)
    cell_header = ParagraphStyle("CellHeader", parent=cell, fontName=BOLD_FONT, textColor=colors.white)
    code = ParagraphStyle("Code", parent=body, fontName="Courier", fontSize=7.7, leading=10.1,
                          leftIndent=6, rightIndent=6, borderColor=colors.HexColor("#D9D9D9"),
                          borderWidth=0.5, borderPadding=6, backColor=colors.HexColor("#F7F8F7"), spaceAfter=7)

    doc = SimpleDocTemplate(str(OUTPUT), pagesize=letter, rightMargin=0.75 * inch,
                            leftMargin=0.75 * inch, topMargin=0.78 * inch, bottomMargin=0.72 * inch,
                            title="Food Cold-Chain Excursion and Batch-Quarantine Coordinator",
                            author="Group 48")
    available = letter[0] - doc.leftMargin - doc.rightMargin
    story = []
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    i = 0
    cover_paragraphs = 0
    after_cover = False
    while i < len(lines):
        raw = lines[i].strip()
        if not raw:
            i += 1
            continue
        if raw.startswith("```"):
            i += 1
            block = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i].rstrip())
                i += 1
            wrapped = []
            for line in block:
                wrapped.append(textwrap.fill(line, width=105, subsequent_indent="   ",
                                             replace_whitespace=False, drop_whitespace=False))
            escaped_code = "<br/>".join(escape(plain(x)) for x in "\n".join(wrapped).splitlines())
            story.append(Paragraph(escaped_code, code))
            i += 1
            continue
        if raw.startswith("!["):
            match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", raw)
            if match:
                image_path = (ROOT / match.group(2)).resolve()
                if image_path.exists():
                    img = ReportImage(str(image_path), width=available, height=available * 0.62, kind="proportional")
                    img.hAlign = "CENTER"
                    caption_index = i + 1
                    while caption_index < len(lines) and not lines[caption_index].strip():
                        caption_index += 1
                    if caption_index < len(lines) and lines[caption_index].strip().startswith("*Figure "):
                        figure_caption = Paragraph(inline_markup(lines[caption_index].strip()), caption)
                        story.append(KeepTogether([img, figure_caption]))
                        i = caption_index
                    else:
                        story.append(KeepTogether([img]))
                else:
                    story.append(Paragraph(f"[Figure unavailable: {escape(match.group(1))}]", caption))
            i += 1
            continue
        if raw.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                line = lines[i].strip()
                values = split_table_row(line)
                if values and all(re.fullmatch(r":?-{2,}:?", value.replace(" ", "")) for value in values):
                    i += 1
                    continue
                table_lines.append(values)
                i += 1
            if table_lines:
                story.append(make_table(table_lines, cell, cell_header, available))
                story.append(Spacer(1, 6))
            continue
        if raw.startswith("# "):
            text = raw[2:]
            story.append(Paragraph(inline_markup(text), title))
            i += 1
            continue
        if raw.startswith("## "):
            text = raw[3:]
            if text.strip().lower() == "abstract" and not after_cover:
                story.append(PageBreak())
                after_cover = True
            if text.strip().lower().startswith("7. contribution plan"):
                story.append(PageBreak())
            if text.strip().lower().startswith("appendix a."):
                story.append(PageBreak())
            story.append(Paragraph(inline_markup(text), h1))
            i += 1
            continue
        if raw.startswith("### "):
            story.append(Paragraph(inline_markup(raw[4:]), h2))
            i += 1
            continue
        if raw.startswith("#### "):
            story.append(Paragraph(inline_markup(raw[5:]), h2))
            i += 1
            continue
        if raw.startswith("**Team completion copy:**"):
            story.append(Paragraph(inline_markup(raw), status))
            i += 1
            cover_paragraphs += 1
            continue
        if raw.startswith("**AIMLCZG") or raw.startswith("**Group 48**"):
            story.append(Paragraph(inline_markup(raw.replace("  ", " ")), meta))
            i += 1
            cover_paragraphs += 1
            continue
        # Join soft-wrapped source lines into a single readable paragraph.
        paragraph_lines = [raw]
        i += 1
        while i < len(lines):
            candidate = lines[i].strip()
            if (not candidate or candidate.startswith(("#", "|", "```", "!["))):
                break
            paragraph_lines.append(candidate)
            i += 1
        text = " ".join(paragraph_lines)
        style = body
        if text.startswith("**Team completion copy:**"):
            style = status
        story.append(Paragraph(inline_markup(text), style))
        cover_paragraphs += 1

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return OUTPUT


if __name__ == "__main__":
    print(build())
