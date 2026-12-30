"""Rigenera le figure della relazione a partire dalle consegne P12.

Le tavole sono già pronte per LaTeX. Per rigenerarle dalla radice, usare
l'ambiente requirements-data.txt con reportlab==5.2.0 e pypdfium2==5.15.2.

python scripts/colab_archive_parts.py restore outputs/consegna-emilio-lokrum.zip.parts.json
python Documenti/figure/genera_tavole.py

I JPEG e le annotazioni SeaClear v1 sono di Đuraš et al., CC BY 4.0.
Le coordinate delle immagini partono da zero, in alto a sinistra.
"""
import csv
import json
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pypdfium2 as pdfium
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
PACKAGES = ROOT / "outputs"
EVIDENCE = ROOT / "Documenti/evidenze"
TEST = EVIDENCE / "emilio/giorno-12-lokrum"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
from evaluate_final_campaign import state_image
from seaclear.evaluate import original_probability

WIDTH, GAP = 480, 6
FULL = (0, 0, 1920, 1080)
INK = "#263E4B"
TEAL = "#07675F"
BLUE = "#335E8F"


def sheet(height):
    return Canvas(BytesIO(), pagesize=(WIDTH, height), invariant=1)


def finish(c, name):
    """Esporta solo il pannello, senza rasterizzare il testo della relazione."""
    with pdfium.PdfDocument(c.getpdfdata()) as document:
        page = document[0]
        page.render(scale=4).to_pil().save(DIR / (name + ".png"))


def label(c, x, y, text, size=10):
    c.setFont("Helvetica-Bold", size)
    c.setFillColor(HexColor(INK))
    c.drawString(x, y, text)


def pointer(c, x, y, direction=-1):
    c.saveState()
    c.setLineCap(1)
    for color, thickness in [("#102F3A", 2.45), ("#FFFCEA", 1.2)]:
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(thickness)
        c.circle(x, y, 6, stroke=1, fill=0)
        c.line(x+direction*4.25, y+4.25, x+direction*14, y+14)
    c.restoreState()


def viewport(c, image, rect, x, top, width):
    l, t, r, b = rect
    scale = width / (r-l)
    iw, ih = image.getSize()
    c.saveState()
    clip = c.beginPath()
    clip.rect(x, top-scale*(b-t), width, scale*(b-t))
    c.clipPath(clip, stroke=0)
    c.drawImage(image, x-l*scale, top-(ih-t)*scale, iw*scale, ih*scale)
    c.restoreState()


def mask(archive, path):
    return np.asarray(Image.open(BytesIO(archive.read(path))), dtype=bool)


def compare(data, answers, counts, name, key, rect, point, models, overview=False,
            show_counts=False):
    sid = "seaclear_" + key
    rgb = data.read(f"data/test/{sid}.jpg")
    valid = mask(data, f"data/test/{sid}_valid.png")
    target = mask(data, f"data/test/{sid}_target.png")
    px, py = point
    assert valid[py, px]
    columns = [(key + "   Foto", ImageReader(BytesIO(rgb))),
               ("Riferimento", ImageReader(state_image(target, valid)))]
    if show_counts:
        columns = columns[1:]
    for method, short in models:
        prediction = mask(answers, f"{method}/masks/{sid}.png")
        for field, region in [("tp", target & prediction), ("fp", ~target & prediction),
                              ("fn", target & ~prediction), ("tn", ~target & ~prediction)]:
            assert (valid & region).sum() == int(counts[sid, method][field])
        values = np.load(BytesIO(answers.read(f"{method}/probabilities/{sid}.npy")), allow_pickle=False)
        score = original_probability(values, (1080, 1920), (144, 256), (0, 56, 0, 56), 256)[py, px]
        if show_counts:
            found = int(counts[sid, method]["tp"])
            title = f"{short}   {found:,}".replace(",", ".")
        else:
            title = f"{short}   {score:.3f}".replace(".", ",")
        columns.append((title, ImageReader(state_image(target, valid, prediction))))
    w = (WIDTH + GAP) / len(columns) - GAP
    l, t, r, b = rect
    scale = w/(r-l)
    height = (b-t)*scale
    header = w*9/16 + 4 if overview else 0
    c = sheet(height + header + 16)
    for i, (title, img) in enumerate(columns):
        x = i*(w+GAP)
        label(c, x, height+header+4.5, title)
        if overview:
            viewport(c, img, FULL, x, height+header, w)
            c.setStrokeColor(HexColor("#FFFFFF"))
            c.setLineWidth(.9)
            c.rect(x+l*w/1920, height+header-b*w/1920+.5,
                   (r-l)*w/1920-.5, (b-t)*w/1920-.5, stroke=1, fill=0)
        viewport(c, img, rect, x, height, w)
        if not show_counts:
            pointer(c, x+(px-l)*scale, (b-py)*scale)
    finish(c, name)


def colors_panel():
    with ZipFile(PACKAGES / "consegna-emilio-day6-enhancement.zip") as archive:
        img = ImageReader(BytesIO(archive.read("audit/tavola-01.jpg")))
    w = (WIDTH-2*GAP)/3
    h = w*9/16
    c = sheet(h+16)
    for i, title in enumerate(["1   Originale", "2   Colori bilanciati", "3   Contrasto locale"]):
        x = i*(w+GAP)
        label(c, x, h+4.5, title)
        viewport(c, img, (384*i, 23, 384*(i+1), 239), x, h, w)
        pointer(c, x+w*210/384, w*52/384, 1)
    finish(c, "bistrina-colore")


def geometry(data):
    """Mostra il riempimento come schema, con la stessa geometria dell'inferenza."""
    prefix = "data/test/seaclear_01486"
    photo = ImageReader(BytesIO(data.read(prefix+".jpg")))
    valid = mask(data, prefix+"_valid.png")
    target = mask(data, prefix+"_target.png")
    reference = ImageReader(state_image(target, valid))
    assert valid[800, 1640] and target[800, 1640]
    c = sheet(96)
    for x, image, title in [(0, photo, "01486   Foto originale"),
                            (338, reference, "Riferimento")]:
        label(c, x, 84, title)
        viewport(c, image, FULL, x, 80, 142)
        pointer(c, x+142*1640/1920, 80-142*800/1920)
    label(c, 177, 84, "Ingresso 256 x 256")
    c.setFillColor(HexColor(INK))
    c.rect(184, 0, 80, 80, stroke=0, fill=1)
    viewport(c, photo, FULL, 184, 62.5, 80)
    for y in (8.75, 71.25):
        c.setStrokeColor(HexColor(INK))
        c.line(265, y, 275, y)
        label(c, 279, y-3, "56 righe", 9.5)
    finish(c, "lokrum-geometria")


def risk_panel():
    img = ImageReader(str(DIR / "lokrum-rischio-copertura.png"))
    assert img.getSize() == (2130, 1044)
    with (TEST / "q3-sintesi.csv").open(encoding="utf-8") as file:
        rows = {r["indicator"]: r for r in csv.DictReader(file)}
    scale = WIDTH/2130
    c = sheet(1044*scale)
    c.drawImage(img, 0, 0, WIDTH, 1044*scale)
    # Limiti dei due assi del grafico originale in pixel.
    for name, coverage, text, dx, dy in [
        ("casuale_atteso", 1., "1   Tutti", -60, 41),
        ("entropia", float(rows["entropia"]["coverage"]), "2   Entropia", -26, -48)
    ]:
        x = (222+1834*coverage)*scale
        y = (142+784*float(rows[name]["risk"]))*scale
        c.setStrokeColor(HexColor(INK))
        c.circle(x, y, 4)
        c.line(x+dx*.08, y+dy*.08, x+dx, y+dy)
        label(c, x+dx-20, y+dy+(4 if dy>0 else -13), text, 11)
    finish(c, "lokrum-rischio-annotato")


def bar_chart(name, names, data, legend, unit, maximum):
    """Barre con origine comune a zero e valori leggibili anche in scala di grigi."""
    c = sheet(20 + 20*len(names))
    for j, text in enumerate(legend):
        x = 106+j*189
        c.setFillColor(HexColor((TEAL, BLUE)[j]))
        c.rect(x, len(names)*20+6, 9, 9, stroke=0, fill=1)
        label(c, x+14, len(names)*20+7, text)
    for i, (row, values) in enumerate(zip(names, data)):
        base = (len(names)-i-1)*20
        label(c, 0, base+6, row)
        for j, v in enumerate(values):
            x = 106+j*189
            width = (325 if len(legend)==1 else 131) * v/maximum
            c.setFillColor(HexColor((TEAL, BLUE)[j]))
            c.rect(x, base+5, width, 10, stroke=0, fill=1)
            label(c, x+width+5, base+6, f"{v:.2f}".replace(".", ",")+unit)
    finish(c, name)


def main():
    with (TEST / "per-immagine.csv").open(encoding="utf-8") as file:
        counts = {(row["sample_id"], row["method"]): row for row in csv.DictReader(file)}
    with ZipFile(PACKAGES / "p12-cpu-v1-final-v1-lokrum/pacchetto-lokrum-valutazione.zip") as data, \
            ZipFile(PACKAGES / "consegna-emilio-lokrum.zip") as answers:
        geometry(data)
        ab = [("A_RAW", "A"), ("B_ENHANCED", "B")]
        compare(data, answers, counts, "lokrum-cavo", "03321", (320,150,1420,700),
                (853,400), [ab[1]], overview=True)
        compare(data, answers, counts, "lokrum-contenitore", "04682", (1120,868,1544,1080),
                (1355,1004), ab, overview=True)
        compare(data, answers, counts, "lokrum-robot", "03460", (1408,824,1920,1080),
                (1763,992), ab, overview=True)
        compare(data, answers, counts, "lokrum-pesci", "03560", (420,420,940,680), (662,551),
                [("C_RAW", "C RAW"), ("C_ENHANCED", "C Enhanced")])
        compare(data, answers, counts, "lokrum-viste-c", "04682", (1120,868,1544,1080),
                (1355,1004), [("C_RAW", "C RAW"), ("C_ENHANCED", "C Enhanced"),
                               ("C_MEAN", "C media")], show_counts=True)
        (DIR / "lokrum-03321.jpg").write_bytes(data.read("data/test/seaclear_03321.jpg"))
    colors_panel()
    risk_panel()
    with (TEST / "globali.csv").open(encoding="utf-8") as file:
        metrics = {row["method"]: row for row in csv.DictReader(file)}
    rates = [[100*float(metrics[m][k]) for k in ("bio_fp_rate","robot_fp_rate")]
             for m in ("A_RAW","B_ENHANCED","C_RAW")]
    bar_chart("lokrum-falsi-allarmi", ["A RAW","B Enhanced","C RAW"], rates,
              ["Organismi","Robot"], "%", 100)
    timings = json.loads((EVIDENCE/"daniel/giorno-12-lokrum-integrita-e-tempi.json").read_text(
        encoding="utf-8"))["seconds_per_model"]
    bar_chart("lokrum-tempi", ["A RAW","B Enhanced","C a due viste"],
              [[timings[m]] for m in ("A_RAW","B_ENHANCED","C_SHARED")],
              ["Tempo su CPU per 100 fotografie"], " s", 50)


if __name__ == "__main__":
    main()
