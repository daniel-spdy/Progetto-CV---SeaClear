"""Impagina la relazione e le note SeaClear a partire dai sorgenti Markdown."""

import csv
from html import escape
from pathlib import Path
import re

import matplotlib
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, FrameBreak, Image, PageBreak, PageTemplate, Paragraph,
    SimpleDocTemplate, Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "Documenti"
RESULTS = DOCS / "evidenze/emilio/giorno-12-lokrum"
PUBLISH = ROOT / "output/pdf"
CHART = DOCS / "figure/lokrum-rischio-copertura.png"
MARGIN = 49
WIDTH = A4[0] - 2 * MARGIN
INK = "#172635"
SECONDARY = "#425467"
ACCENT = "#135969"
RULE = "#D3DFE4"


def styles():
    fonts = Path(matplotlib.get_data_path()) / "fonts/ttf"
    for name in ("DejaVuSans", "DejaVuSans-Bold", "DejaVuSans-Oblique", "DejaVuSerif"):
        pdfmetrics.registerFont(TTFont(name, fonts / f"{name}.ttf"))
    pdfmetrics.registerFontFamily("DejaVuSans", normal="DejaVuSans", bold="DejaVuSans-Bold",
                                  italic="DejaVuSans-Oblique", boldItalic="DejaVuSans-Bold")
    body = ParagraphStyle("body", fontName="DejaVuSans", fontSize=10.6, leading=15.4,
                          spaceAfter=8, textColor=colors.HexColor(INK), splitLongWords=False)
    return {
        "body": body,
        "title": ParagraphStyle("title", parent=body, fontName="DejaVuSerif", fontSize=25,
                                leading=30, spaceAfter=12, textColor=colors.HexColor(INK)),
        "heading": ParagraphStyle("heading", parent=body, fontName="DejaVuSans-Bold", fontSize=15,
                                  leading=19, spaceBefore=7, spaceAfter=8, keepWithNext=True,
                                  textColor=colors.HexColor(ACCENT)),
        "caption": ParagraphStyle("caption", parent=body, fontSize=9, leading=13,
                                  spaceBefore=8, textColor=colors.HexColor(SECONDARY)),
        "cell": ParagraphStyle("cell", parent=body, fontSize=8.2, leading=11,
                               spaceAfter=0, alignment=TA_RIGHT),
        "first_cell": ParagraphStyle("first_cell", parent=body, fontSize=8.2, leading=11,
                                     spaceAfter=0, alignment=TA_LEFT),
        "note": ParagraphStyle("note", parent=body, fontSize=10.2, leading=14, spaceAfter=8),
    }


def inline(text):
    text = escape(text.replace("\u2013", "-").replace("\u2014", "-").replace("\u2011", "-"), quote=False)

    def link(match):
        label, target = match.groups()
        if target.startswith("https://"):
            return f'<link href="{escape(target, quote=True)}" color="{ACCENT}"><u>{label}</u></link>'
        return label

    text = re.sub(r"\[([^]]+)\]\(([^)]+)\)", link, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
    return re.sub(r"`([^`]+)`", r"\1", text)


def paragraph(text, style):
    return Paragraph(inline(text), style)


def markdown_table(lines, style):
    rows = [line.strip().strip("|").split("|") for line in lines]
    assert len(rows) >= 3 and all(set(cell.strip()) <= {"-", ":"} for cell in rows[1])
    widths = {3: [0.26, 0.13, 0.61], 6: [0.21, 0.151, 0.151, 0.15, 0.169, 0.169],
              7: [0.23, 0.09, 0.15, 0.13, 0.14, 0.13, 0.13],
              8: [0.17, 0.112, 0.12, 0.12, 0.12, 0.12, 0.119, 0.119]}[len(rows[0])]
    content = []
    for i, row in enumerate([rows[0], *rows[2:]]):
        first_left = len(row) == 3
        content.append([paragraph(f"**{cell.strip()}**" if i == 0 else cell.strip(),
                                  style["first_cell"] if j == 0 or first_left and j == 2 else style["cell"])
                        for j, cell in enumerate(row)])
    table = Table(content, colWidths=[WIDTH * portion for portion in widths], hAlign="LEFT", repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E3EFF1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7F9")]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor(RULE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def draw_risk_chart():
    with (RESULTS / "q3-curve.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with (RESULTS / "q3-sintesi.csv").open(encoding="utf-8-sig", newline="") as stream:
        operating = {row["indicator"]: row for row in csv.DictReader(stream)}
    series = (("entropia", "Entropia", "#0D6473", "-", "o"),
              ("disaccordo", "Disaccordo", "#A04212", "--", "s"),
              ("combinato", "Combinato", "#65468A", "-.", "^"),
              ("casuale_atteso", "Casuale atteso", "#475569", ":", None))
    fig, axis = plt.subplots(figsize=(7.1, 3.48), layout="constrained")
    for name, label, colour, line, marker in series:
        curve = [row for row in rows if row["indicator"] == name]
        assert len(curve) == 100
        axis.plot([float(row["coverage"]) for row in curve], [float(row["risk"]) for row in curve],
                  label=label, color=colour, linestyle=line, linewidth=1.8)
        if marker:
            point = operating[name]
            axis.scatter(float(point["coverage"]), float(point["risk"]), s=34, marker=marker,
                         color=colour, edgecolor="white", linewidth=0.6, zorder=5)
    axis.set(xlabel="Copertura effettiva dei pixel validi", ylabel="Rischio sui pixel mantenuti",
             xlim=(0, 1), ylim=(0, 1))
    axis.xaxis.set_major_formatter(PercentFormatter(1))
    axis.yaxis.set_major_formatter(PercentFormatter(1))
    axis.set_axisbelow(True)
    axis.grid(color="#E1E9EB", linewidth=0.6)
    axis.spines[["right", "top"]].set_visible(False)
    axis.legend(loc="upper center", ncols=4, frameon=False, bbox_to_anchor=(0.5, 1.16), fontsize=9)
    CHART.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHART, dpi=300, facecolor="white")
    plt.close(fig)


def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor(RULE))
    canvas.line(MARGIN, 43, A4[0] - MARGIN, 43)
    canvas.setFillColor(colors.HexColor(SECONDARY))
    canvas.setFont("DejaVuSans", 8.5)
    canvas.drawString(MARGIN, 28, "SeaClear P12  /  Computer Vision")
    canvas.drawRightString(A4[0] - MARGIN, 28, str(doc.page))


def render_report(style):
    text = (DOCS / "relazione-bozza.md").read_text(encoding="utf-8")
    text = text.replace("Computer Vision · Bozza della relazione", "Computer Vision · Traccia P12")
    story = []
    for block in text.strip().split("\n\n"):
        if block.startswith("# "):
            story.append(paragraph(block[2:], style["title"]))
        elif block.startswith("## "):
            if block.startswith(("## 3.", "## 5.", "## 7.", "## 8.")):
                story.append(PageBreak())
            story.append(paragraph(block[3:], style["heading"]))
        elif block.startswith("|"):
            story.extend([markdown_table(block.splitlines(), style), Spacer(1, 10)])
        elif block.startswith("!["):
            image = re.fullmatch(r"!\[[^]]+\]\(([^)]+)\)", block).group(1)
            story.extend([PageBreak(), paragraph("Galleria degli errori su Lokrum", style["heading"]),
                          Image(DOCS / image, width=WIDTH, height=495, kind="proportional")])
        elif block.startswith("*Figura 1."):
            story.append(paragraph(block, style["caption"]))
        elif "  \n" in block:
            story.append(Paragraph("<br/>".join(inline(line.rstrip()) for line in block.splitlines()), style["body"]))
        else:
            for line in block.splitlines() if block.startswith("- ") else [" ".join(block.splitlines())]:
                story.append(paragraph(line.removeprefix("- "), style["body"]))
            if block.startswith("Il rischio senza astensione"):
                story.append(Image(CHART, width=WIDTH, height=237, kind="proportional"))
                story.append(paragraph("*Figura 2. Rischio-copertura di C media su Lokrum. I simboli "
                                       "indicano i punti operativi ottenuti con i tagli fissati su Slano.*",
                                       style["caption"]))
    doc = SimpleDocTemplate(str(PUBLISH / "seaclear-relazione.pdf"), pagesize=A4,
                            leftMargin=MARGIN, rightMargin=MARGIN, topMargin=44, bottomMargin=56,
                            invariant=1, title="SeaClear P12 - Relazione", author="Emilio Pascadopoli e Daniel Spedicato")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def render_notes(style):
    frame_width = WIDTH + 12
    frame_height = (A4[1] - 111) / 2
    frames = [Frame(MARGIN - 6, 55 + i * frame_height, frame_width, frame_height) for i in (1, 0)]
    doc = BaseDocTemplate(str(PUBLISH / "seaclear-note-individuali.pdf"), pagesize=A4, invariant=1,
                          title="SeaClear P12 - Note individuali", author="Emilio Pascadopoli e Daniel Spedicato")

    def notes_page(canvas, document):
        footer(canvas, document)
        canvas.setStrokeColor(colors.HexColor(RULE))
        canvas.line(MARGIN, 55 + frame_height + 13, A4[0] - MARGIN, 55 + frame_height + 13)

    doc.addPageTemplates(PageTemplate(id="notes", frames=frames, onPage=notes_page))
    story = []
    for person in ("emilio", "daniel"):
        if story:
            story.append(FrameBreak())
        text = (DOCS / f"evidenze/{person}/nota-individuale.md").read_text(encoding="utf-8")
        title, *paragraphs = text.strip().split("\n\n")
        story.append(paragraph(title.removeprefix("# "), style["heading"]))
        for body in paragraphs:
            story.append(paragraph(" ".join(body.splitlines()), style["note"]))
    doc.build(story)


if __name__ == "__main__":
    PUBLISH.mkdir(parents=True, exist_ok=True)
    styles_by_name = styles()
    draw_risk_chart()
    render_report(styles_by_name)
    render_notes(styles_by_name)
