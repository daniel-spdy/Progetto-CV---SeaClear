"""Prepara il pacchetto del giorno 2 e le tavole per la revisione visiva."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile
import csv

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from seaclear.data import PilotDataset, VALIDITY_POLICY, rasterize_groups


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def make_panel(rgb, masks, row, categories):
    """Mostra insieme RGB, gruppi rasterizzati e supporto della valutazione."""
    display = rgb.resize((600, 338), Image.Resampling.BILINEAR)
    colors = np.zeros((*masks["target"].shape, 3), dtype=np.uint8)
    colors[masks["target"] == 1] = (255, 110, 30)
    colors[masks["bio"] == 1] = (40, 235, 100)
    colors[masks["robot"] == 1] = (60, 170, 255)
    color_image = Image.fromarray(colors).resize(display.size, Image.Resampling.NEAREST)
    annotated = Image.blend(display, color_image, 0.4)
    # La terza vista rende visibili i pixel esclusi, inclusi i conflitti semantici.
    support = np.full_like(colors, 100)
    valid = masks["valid"].astype(bool)
    support[valid & (masks["target"] == 0)] = (40, 180, 90)
    support[valid & (masks["target"] == 1)] = (255, 110, 30)
    support[masks["conflict"] == 1] = (240, 40, 180)
    panel = Image.new("RGB", (1800, 420), "white")
    for x, image in [(0, display), (600, annotated),
                     (1200, Image.fromarray(support).resize(display.size, Image.Resampling.NEAREST))]:
        panel.paste(image, (x, 82))
    font = ImageFont.load_default(size=17)
    text = (f"{row['sample_id']} | {row['site']} | {row['camera']} | {row['split']}\n"
            f"Classi: {', '.join(categories)}\n"
            "RGB / gruppi (arancio debris, verde bio, azzurro robot) / validita (grigio ignorato, rosa conflitto)")
    ImageDraw.Draw(panel).text((8, 3), text, fill="black", font=font)
    return panel


def run(args):
    output = args.output.resolve()
    dataset = args.dataset_root.resolve()
    if output == dataset or output.is_relative_to(dataset):
        raise ValueError("Il pacchetto deve essere esterno al dataset originale.")
    if output.exists():
        raise FileExistsError("Scegliere una destinazione nuova per conservare i risultati precedenti.")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    source_json = dataset / "dataset.json"
    if sha256(source_json) != config["source_json_sha256"]:
        raise ValueError("Il JSON locale differisce dalla copia verificata nel giorno 1.")
    if config["validity_policy"] != VALIDITY_POLICY:
        raise ValueError("Policy non supportata.")
    ids = config["source_image_ids"]
    if len(ids) != 20 or len(set(ids)) != 20:
        raise ValueError("Il pilota deve contenere 20 ID distinti.")
    inventory = ROOT / "Documenti/evidenze/emilio/giorno-01-associazione-immagini.csv"
    with inventory.open(encoding="utf-8", newline="") as stream:
        by_id = {int(r["source_image_id"]): r for r in csv.DictReader(stream)}
    selected = [by_id[i] for i in ids]
    if any((r["site"], r["planned_split"]) not in {("Bistrina", "train"), ("Slano", "val")}
           for r in selected):
        raise ValueError("Selezione esterna allo sviluppo.")
    taxonomy_path = ROOT / config["taxonomy_path"]
    taxonomy = json.loads(taxonomy_path.read_text(encoding="utf-8"))
    mapping = {c["id"]: c["p12_group"] for c in taxonomy["categories"]}
    source = json.loads(source_json.read_text(encoding="utf-8"))
    categories = {c["id"]: c["name"] for c in source["categories"]}
    if categories != {c["id"]: c["name"] for c in taxonomy["categories"]}:
        raise ValueError("Tassonomia e COCO non corrispondono.")
    annotations = defaultdict(list)
    wanted = set(ids)
    for ann in source["annotations"]:
        if ann["image_id"] in wanted:
            annotations[ann["image_id"]].append(ann)
    images = {im["id"]: im for im in source["images"] if im["id"] in wanted}

    package = output / "pacchetto"
    data = package / "data"
    previews = output / "anteprime"
    data.mkdir(parents=True)
    previews.mkdir()
    manifest, review, panels = [], [], []
    for row in selected:
        image_id = int(row["source_image_id"])
        image_info = images[image_id]
        source_path = dataset / row["path"]
        if source_path.name != image_info["file_name"]:
            raise ValueError("Nome immagine diverso dal record COCO.")
        with Image.open(source_path) as image:
            if image.mode != "RGB" or image.size != (image_info["width"], image_info["height"]):
                raise ValueError("Formato o geometria sorgente inattesi.")
            rgb = image.copy()
        masks = rasterize_groups(annotations[image_id], mapping, rgb.height, rgb.width)
        sid = row["sample_id"]
        shutil.copyfile(source_path, data / f"{sid}.jpg")
        for name, array in masks.items():
            Image.fromarray(array).save(data / f"{sid}_{name}.png")
        entry = {
            "sample_id": sid, "path": f"data/{sid}.jpg", "group_id": row["site"],
            "split": row["planned_split"],
            "source_url": "https://data.4tu.nl/datasets/4f1dff25-e157-4399-a5d4-478055461689",
            "license": "CC-BY-4.0", "label_path": "data/annotations.json",
            "site": row["site"], "camera": row["camera"], "source_image_id": image_id,
            "dataset_version": f"local-coco-sha256:{config['source_json_sha256']}",
            "mask_path": f"data/{sid}_target.png", "valid_path": f"data/{sid}_valid.png",
            "bio_path": f"data/{sid}_bio.png", "robot_path": f"data/{sid}_robot.png",
            "conflict_path": f"data/{sid}_conflict.png", "validity_policy": VALIDITY_POLICY,
        }
        manifest.append(entry)
        class_names = sorted({categories[a["category_id"]] for a in annotations[image_id]})
        review.append({"sample_id": sid, "site": row["site"], "camera": row["camera"],
                       "split": row["planned_split"], "category_names": ";".join(class_names),
                       "valid_pixels": int(masks["valid"].sum()),
                       "valid_debris_pixels": int((masks["target"] & masks["valid"]).sum()),
                       "conflict_pixels": int(masks["conflict"].sum()),
                       "visual_review": "da_ispezionare", "notes": ""})
        panel = make_panel(rgb, masks, entry, class_names)
        panel.save(previews / f"{sid}.jpg", quality=92)
        panels.append(panel)
    save_csv(package / "manifest.csv", manifest)
    save_csv(output / "controllo-visivo.csv", review)
    save_json(data / "annotations.json", {"images": [images[i] for i in ids],
              "annotations": [a for i in ids for a in annotations[i]], "categories": source["categories"]})
    save_json(package / "pilot.json", config)
    shutil.copyfile(taxonomy_path, package / "taxonomy.json")
    (package / "ATTRIBUZIONE.txt").write_text(
        "SeaClear Marine Debris Detection & Segmentation Dataset, 2024.\n"
        "Autori: Antun Duras, Athina Ilioudi, Ben Wolf, Ivana Palunko, Bart De Schutter.\n"
        "Fonte: https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1\n"
        "Licenza: CC BY 4.0 https://creativecommons.org/licenses/by/4.0/\n"
        "Derivati: maschere COCO binarie per gruppi e validita sui soli poligoni annotati.\n"
        "Conflitti debris/negativi e fondo non annotato esclusi dal pilota.\n",
        encoding="utf-8")
    for start in range(0, 20, 4):
        sheet = Image.new("RGB", (1800, 1680), "white")
        for index, panel in enumerate(panels[start:start + 4]):
            sheet.paste(panel, (0, index * 420))
        sheet.save(previews / f"tavola-{start // 4 + 1:02d}.jpg", quality=92)
    counts = dict(Counter(r["split"] for r in manifest))
    if counts != {"val": 8, "train": 12}:
        raise ValueError(f"Ripartizione inattesa: {counts}")
    after_resize = {}
    for split in ("train", "val"):
        loader = PilotDataset(package / "manifest.csv", split=split, size=config["size"],
                              mean=config["mean"], std=config["std"])
        for sample in loader:
            if not sample["valid"].any():
                raise ValueError(f"Campione senza pixel validi dopo resize: {sample['sample_id']}")
            after_resize[sample["sample_id"]] = int(sample["valid"].sum())
    receipt = {p.relative_to(package).as_posix(): sha256(p)
               for p in sorted(package.rglob("*")) if p.is_file()}
    save_json(package / "receipt.json", receipt)
    archive = output / "pacchetto-pilota.zip"
    # Date e ordine fissi rendono lo ZIP confrontabile fra rigenerazioni.
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(package.rglob("*")):
            if path.is_file():
                info = zipfile.ZipInfo(path.relative_to(package).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, path.read_bytes())
    archive.with_suffix(".zip.sha256").write_text(sha256(archive) + "  " + archive.name + "\n", encoding="utf-8")
    report = {"responsible": "Emilio Pascadopoli", "date": datetime.now(timezone.utc).isoformat(),
              "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "python": platform.python_version(),
              "versions": {p: version(p) for p in ("numpy", "pillow", "pycocotools")},
              "sources_sha256": {p: sha256(ROOT / p) for p in ["scripts/prepare_pilot.py", "src/seaclear/data.py",
                                    "configs/pilot_day2.json", "requirements-data.txt"]},
              "source_json_sha256": sha256(source_json), "inventory_sha256": sha256(inventory),
              "taxonomy_sha256": sha256(taxonomy_path), "manifest_sha256": sha256(package / "manifest.csv"),
              "archive_sha256": sha256(archive), "archive_bytes": archive.stat().st_size,
              "counts": counts, "validity_policy": VALIDITY_POLICY,
              "valid_pixels_after_resize": after_resize, "optimizer_updates": 0,
              "status": "PREPARED_AWAITING_VISUAL_REVIEW_AND_DANIEL_PREDICTIONS"}
    save_json(output / "rapporto.json", report)
    print(json.dumps({k: report[k] for k in ("counts", "archive_bytes", "archive_sha256", "status")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, default=ROOT / "Seaclear Marine Debris Dataset")
    parser.add_argument("--config", type=Path, default=ROOT / "configs/pilot_day2.json")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/giorno-02-pilota")
    run(parser.parse_args())
