"""Inventario del giorno 1 e anteprime annotate dei soli siti di sviluppo.

Le fonti ufficiali sono fissate a un commit. Il programma legge gli originali,
scrive soltanto nell'output indicato e lascia il test alla verifica amministrativa.
Le anteprime visualizzano i poligoni originali senza produrre maschere di training.
"""

import argparse
import ast
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
import csv

import PIL
from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
SOURCE_COMMIT = "0e15f22ebc651a59322d8de0a0c27a2c3f9a12f9"
SOURCE_BASE = f"https://raw.githubusercontent.com/adjuras/seaclear-dataset/{SOURCE_COMMIT}/"
SOURCE_FILES = {
    "piechart.py": "visualization/piechart.py",
    "domains.json": "visualization/data/domain_labels_site_sensor_fix.json",
    "visualize_annotations.py": "visualization/visualize_annotations.py",
}
DEVELOPMENT = {"Bistrina", "Slano"}
SPLITS = {"Bistrina": "train", "Slano": "val", "Lokrum": "test"}
COLORS = {"debris": (255, 110, 30), "bio": (40, 235, 100), "robot": (60, 170, 255)}
CAMERA_DOMAINS = {"Bluerobotics HD": "BlueROV2", "Paralenz Vaquita Gen 2": "Paralenz",
                  "Paralenz Vaquita": "Paralenz", "SIP-E323CV": "SST"}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_sources(folder, fetch):
    """Scarica piccoli metadati e testo; il codice degli autori viene solo letto."""
    folder.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, relative in SOURCE_FILES.items():
        path = folder / name
        url = SOURCE_BASE + relative
        if fetch:
            with urllib.request.urlopen(url, timeout=30) as response:
                path.write_bytes(response.read())
        if not path.is_file():
            raise FileNotFoundError(f"Fonte mancante {path}; usare --fetch-sources.")
        records[name] = {"url": url, "sha256": sha256(path)}
    tree = ast.parse((folder / "piechart.py").read_text(encoding="utf-8"))
    assignments = [node for node in tree.body if isinstance(node, ast.Assign)]
    groups = next(ast.literal_eval(node.value) for node in assignments
                  if any(isinstance(t, ast.Name) and t.id == "group_dict" for t in node.targets))
    domains = json.loads((folder / "domains.json").read_text(encoding="utf-8"))
    return groups, domains, records


def acquisition_group(site, filename):
    """Il prefisso video è un indizio; i nomi numerici richiedono un gruppo prudente."""
    match = re.fullmatch(r"(.+)_(\d{2}-\d{2}-\d{2})\.jpg", filename)
    if match:
        return f"{site}/video/{match[1]}", "prefisso_filename_candidato_da_verificare"
    return site, "sito_conservativo_acquisizione_non_disponibile"


def valid_polygon(polygon, width, height):
    if not isinstance(polygon, list) or len(polygon) < 6 or len(polygon) % 2:
        return False
    import math
    return all(isinstance(v, (int, float)) and math.isfinite(v) for v in polygon) and all(
        0 <= x <= width and 0 <= y <= height
        for x, y in zip(polygon[::2], polygon[1::2])
    )


def inspect_archive(dataset, output):
    """Elenca il RAR con libarchive/tar senza estrarre immagini o annotazioni."""
    archive = dataset / "Seaclear Marine Debris Dataset.rar"
    tool = shutil.which("tar")
    if not tool:
        raise RuntimeError("Per --list-archive serve tar con supporto RAR.")
    result = subprocess.run([tool, "-tf", str(archive)], capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=60)
    if result.returncode:
        raise RuntimeError(f"Elenco RAR fallito: {result.stderr}")
    listing = output / "rar-elenco.txt"
    listing.write_text(result.stdout, encoding="utf-8")
    entries = [name.replace("\\", "/") for name in result.stdout.splitlines()
               if name.lower().endswith(".jpg")]
    counts = Counter(tuple(name.split("/")[:2]) for name in entries)
    return {"name": archive.name, "bytes": archive.stat().st_size,
            "content_inspected": True, "extracted": False, "tool": tool,
            "jpg_entries": len(entries), "unique_jpg_names": len({Path(p).name for p in entries}),
            "listing_sha256": sha256(listing),
            "files_by_site_camera": [{"site": s, "camera": c, "count": n}
                                     for (s, c), n in sorted(counts.items())]}


def make_previews(dataset, output, candidates, annotations, categories, mapping):
    """Selezione deterministica per coprire domini e negativi difficili nello sviluppo."""
    chosen = []
    for domain in sorted({(r["site"], r["camera"]) for r in candidates}):
        chosen.append(next(r for r in candidates if (r["site"], r["camera"]) == domain))
    predicates = [
        lambda ids: any(mapping[i] == "robot" for i in ids),
        lambda ids: any(mapping[i] == "bio" for i in ids),
        lambda ids: not any(mapping[i] == "debris" for i in ids),
        lambda ids: any(categories[i]["name"] == "unknown_instance" for i in ids),
    ]
    for predicate in predicates:
        match = next((r for r in candidates if r not in chosen and predicate(
            {a["category_id"] for a in annotations[r["source_image_id"]]})), None)
        if match:
            chosen.append(match)
    folder = output / "anteprime"
    folder.mkdir(exist_ok=True)
    review = []
    font = ImageFont.load_default(size=17)
    panels = []
    for row in chosen:
        with Image.open(dataset / row["path"]) as image:
            image.load()
            rgb = image.convert("RGB")
        width, height = rgb.size
        display = ImageOps.contain(rgb, (800, 450))
        layer = display.copy()
        draw = ImageDraw.Draw(layer)
        ids = set()
        for ann in annotations[row["source_image_id"]]:
            ids.add(ann["category_id"])
            color = COLORS[mapping[ann["category_id"]]]
            for polygon in ann["segmentation"]:
                if valid_polygon(polygon, width, height):
                    points = [(x * display.width / width, y * display.height / height)
                              for x, y in zip(polygon[::2], polygon[1::2])]
                    draw.polygon(points, fill=color)
        blended = Image.blend(display, layer, 0.35)
        draw = ImageDraw.Draw(blended)
        for ann in annotations[row["source_image_id"]]:
            for polygon in ann["segmentation"]:
                if valid_polygon(polygon, width, height):
                    points = [(x * display.width / width, y * display.height / height)
                              for x, y in zip(polygon[::2], polygon[1::2])]
                    draw.line(points + points[:1], fill=COLORS[mapping[ann["category_id"]]], width=2)
        panel = Image.new("RGB", (1600, 510), "white")
        panel.paste(display, (0, 60))
        panel.paste(blended, (800, 60))
        ImageDraw.Draw(panel).text((8, 5), f"{row['sample_id']} | {row['site']} | {row['camera']}\n"
                                  "RAW / poligoni: arancio debris, verde bio, azzurro robot",
                                  fill="black", font=font)
        panel.save(folder / f"{row['sample_id']}.jpg", quality=92)
        panels.append(panel)
        review.append({"sample_id": row["sample_id"], "site": row["site"],
                       "camera": row["camera"], "path": row["path"],
                       "category_names": ";".join(categories[i]["name"] for i in sorted(ids)),
                       "annotations": len(annotations[row["source_image_id"]]),
                       "visual_review": "da_ispezionare", "notes": ""})
    for start in range(0, len(panels), 3):
        sheet = Image.new("RGB", (1600, 510 * len(panels[start:start + 3])), "white")
        for index, panel in enumerate(panels[start:start + 3]):
            sheet.paste(panel, (0, index * 510))
        sheet.save(folder / f"tavola-{start // 3 + 1:02d}.jpg", quality=92)
    write_csv(output / "controllo-visivo.csv", review, list(review[0]))
    return [r["sample_id"] for r in chosen]


def run(args):
    dataset = args.dataset_root.resolve()
    output = args.output.resolve()
    if output == dataset or output.is_relative_to(dataset):
        raise ValueError("L'output deve essere esterno ai dati originali.")
    output.mkdir(parents=True, exist_ok=True)
    material_groups, domains, sources = read_sources(output / "fonti", args.fetch_sources)
    annotation_path = dataset / "dataset.json"
    data = json.loads(annotation_path.read_text(encoding="utf-8"))
    images = {im["id"]: im for im in data["images"]}
    by_name = defaultdict(list)
    for image in data["images"]:
        by_name[image["file_name"]].append(image)
    if len(images) != len(data["images"]):
        raise ValueError("ID immagine duplicati.")
    categories = {c["id"]: c for c in data["categories"]}
    if set(c["name"] for c in categories.values()) != set(material_groups):
        raise ValueError("Categorie locali e mapping degli autori non coincidono.")
    mapping = {i: ("bio" if material_groups[c["name"]] in {"plant", "animal"}
                   else "robot" if material_groups[c["name"]] == "robot" else "debris")
               for i, c in categories.items()}
    taxonomy = [{**c, "official_material_group": material_groups[c["name"]],
                 "p12_group": mapping[i]} for i, c in sorted(categories.items())]
    (output / "tassonomia.json").write_text(json.dumps({
        "sources": sources, "categories": taxonomy,
        "policy": "animal e plant -> bio; robot -> robot; materiali e other_debris -> debris",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    inventory, issues = [], []
    names = defaultdict(list)
    file_counts = Counter()
    readable = Counter()
    for path in sorted(dataset.glob("*/*/*")):
        if not path.is_file():
            continue
        site, camera = path.relative_to(dataset).parts[:2]
        file_counts[(site, camera, path.suffix.lower())] += 1
        if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        matches = by_name.get(path.name, [])
        names[path.name].append(path.relative_to(dataset).as_posix())
        image = matches[0] if len(matches) == 1 else None
        domain_id = domains.get(path.name)
        official_domain = domains["domain_names"][domain_id] if isinstance(domain_id, int) else ""
        domain_parts = official_domain.replace("\\", "/").split("/") if official_domain else []
        group, basis = acquisition_group(site, path.name)
        row = {"sample_id": f"seaclear_{image['id']:05d}" if image else "",
               "source_image_id": image["id"] if image else "",
               "path": path.relative_to(dataset).as_posix(), "site": site, "camera": camera,
               "planned_split": SPLITS.get(site, "excluded"), "group_id_candidate": group,
               "group_basis": basis, "official_domain": official_domain,
               "annotation_record_matches": len(matches), "header_status": "non_aperto"}
        if image is None or domain_parts[1:] != [site, CAMERA_DOMAINS.get(camera)]:
            issues.append({"path": row["path"], "issue": "associazione_o_sito_da_verificare"})
        if site in DEVELOPMENT and image:
            try:
                with Image.open(path) as rgb:
                    dimensions, mode = rgb.size, rgb.mode
                    rgb.verify()
                if dimensions != (image["width"], image["height"]) or mode != "RGB":
                    raise ValueError("Geometria o modalita diversa dal record COCO")
                row["header_status"] = "RGB_geometria_e_verify_ok"
                readable[(site, camera)] += 1
            except (OSError, ValueError, SyntaxError) as exc:
                row["header_status"] = str(exc)
                issues.append({"path": row["path"], "issue": str(exc)})
        inventory.append(row)
    if not inventory:
        raise ValueError("Nessuna immagine trovata nelle cartelle sito/telecamera.")
    duplicate_names = {k: v for k, v in names.items() if len(v) > 1}
    write_csv(output / "inventario.csv", inventory, list(inventory[0]))
    local_names = set(names)
    missing = [{"source_image_id": im["id"], "file_name": im["file_name"],
                "official_domain": domains["domain_names"][domains[im["file_name"]]]
                if isinstance(domains.get(im["file_name"]), int) else "sconosciuto"}
               for im in data["images"] if im["file_name"] not in local_names]
    write_csv(output / "record-senza-file-locale.csv", missing,
              ["source_image_id", "file_name", "official_domain"])

    development = [r for r in inventory if r["site"] in DEVELOPMENT and r["annotation_record_matches"] == 1]
    dev_ids = {r["source_image_id"] for r in development}
    annotations = defaultdict(list)
    for annotation in data["annotations"]:
        if annotation["image_id"] in dev_ids:
            annotations[annotation["image_id"]].append(annotation)
    invalid = []
    for image_id, anns in annotations.items():
        im = images[image_id]
        for ann in anns:
            segmentation = ann["segmentation"]
            if not isinstance(segmentation, list) or not segmentation or not all(
                valid_polygon(p, im["width"], im["height"]) for p in segmentation
            ):
                invalid.append(ann["id"])
    selected = make_previews(dataset, output, development, annotations, categories, mapping)
    summary = {
        "responsible": "Emilio Pascadopoli", "date": datetime.now(timezone.utc).isoformat(),
        "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "script_sha256": sha256(__file__), "dataset_json_sha256": sha256(annotation_path),
        "readme_sha256": sha256(dataset / "README.txt"),
        "python": platform.python_version(), "pillow": PIL.__version__, "sources": sources,
        "platform": platform.platform(), "cpu": platform.processor(), "executable": sys.executable,
        "dataset_records": {"images": len(images), "annotations": len(data["annotations"]),
                            "categories": len(categories)},
        "files_by_site_camera": [{"site": s, "camera": c, "extension": e, "count": n}
                                 for (s, c, e), n in sorted(file_counts.items())],
        "local_images": len(inventory), "local_matched": sum(r["annotation_record_matches"] == 1 for r in inventory),
        "metadata_without_local_file": len(missing), "duplicate_local_filenames": duplicate_names,
        "issues": issues, "development_header_verified": sum(readable.values()),
        "development_annotations": sum(map(len, annotations.values())),
        "development_invalid_polygon_annotation_ids": invalid,
        "development_preview_ids": selected,
        "rar": inspect_archive(dataset, output) if args.list_archive else {
                "name": "Seaclear Marine Debris Dataset.rar",
                "bytes": (dataset / "Seaclear Marine Debris Dataset.rar").stat().st_size
                if (dataset / "Seaclear Marine Debris Dataset.rar").exists() else None,
                "content_inspected": False, "extracted": False},
        "test_policy": "Lokrum solo nomi, ID, percorsi e domini. JPEG e annotazioni del test esclusi dai controlli visivi e geometrici.",
        "limits": ["verify JPEG controlla la struttura; decodifica completa solo sulle anteprime selezionate",
                   "prefissi video sono candidati; nomi numerici non identificano immersioni",
                   "nessuna decisione finale sul fondo non annotato o sulla rasterizzazione del training"],
    }
    (output / "rapporto.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ["local_images", "local_matched", "metadata_without_local_file",
                      "development_header_verified", "development_annotations", "issues",
                      "development_invalid_polygon_annotation_ids", "development_preview_ids"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, default=ROOT / "Seaclear Marine Debris Dataset")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/giorno-01-dati")
    parser.add_argument("--fetch-sources", action="store_true", help="Scarica le tre fonti al commit fissato.")
    parser.add_argument("--list-archive", action="store_true", help="Elenca il RAR con tar, senza estrazione.")
    run(parser.parse_args())
