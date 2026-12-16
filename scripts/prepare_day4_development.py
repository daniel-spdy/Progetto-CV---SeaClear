"""Costruisce il pacchetto di sviluppo congelato e verifica le contaminazioni."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from importlib.metadata import version
from itertools import combinations
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import zipfile

import numpy as np
from PIL import Image

from prepare_pilot import ROOT, make_panel, save_csv, save_json, sha256
from seaclear.data import PilotDataset, VALIDITY_POLICY, rasterize_groups
from select_day3_sample import check_source


SELECTION = ROOT / "configs/day3_cpu_sample.json"
BASELINE = ROOT / "configs/baseline_ab_cpu.json"
EVIDENCE = ROOT / "Documenti/evidenze/emilio"
MANIFESTS = ROOT / "manifests"
SITES = {"train": "Bistrina", "val": "Slano", "test": "Lokrum"}
FIELDS = {"target": "mask_path", **{m: f"{m}_path" for m in ("valid", "bio", "robot", "conflict")}}
MAX_HAMMING = 16
MAX_RGB_MAE = 4.0
MIN_GRADIENT_MATCH = 0.70
GRADIENT_SHIFT = 4


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def checked_manifests(selection, baseline):
    paths = (MANIFESTS / "p12-cpu-v1-sviluppo.csv", MANIFESTS / "p12-cpu-v1-test.csv")
    checksums = {}
    for line in (MANIFESTS / "p12-cpu-v1.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split()
        checksums[Path(name).name] = digest
    for path in paths:
        check_source(path, checksums[path.name])
    if checksums[paths[0].name] != baseline["development_manifest_sha256"]:
        raise ValueError("Manifest di sviluppo diverso dalla configurazione A/B.")
    development, test = map(read_csv, paths)
    rows = development + test
    if (Counter(r["split"] for r in rows) != selection["counts"]
            or len({r["sample_id"] for r in rows}) != len(rows)
            or len({r["source_image_id"] for r in rows}) != len(rows)
            or len({r["path"] for r in rows}) != len(rows)
            or any(r["site"] != SITES[r["split"]] or r["group_id"] != r["site"]
                   or r["validity_policy"] != VALIDITY_POLICY for r in rows)
            or any(r["split"] == "test" for r in development)
            or any(r["split"] != "test" for r in test)):
        raise ValueError("Identità, split, siti o pixel validi incoerenti.")
    return development, test, checksums


def originals(dataset, row):
    return dataset / Path(row["path"]).relative_to("Seaclear Marine Debris Dataset")


def fingerprint(path):
    with Image.open(path) as rgb:
        if rgb.mode != "RGB" or rgb.format != "JPEG":
            raise ValueError(f"Originale non JPEG RGB: {path.name}")
        pixel_hash = hashlib.sha256(f"{rgb.size}:".encode("ascii") + rgb.tobytes()).hexdigest()
        gray = rgb.convert("L")
        horiz = np.asarray(gray.resize((9, 8), Image.Resampling.LANCZOS))
        vert = np.asarray(gray.resize((8, 9), Image.Resampling.LANCZOS))
        bits = np.concatenate(((horiz[:, 1:] > horiz[:, :-1]).ravel(),
                               (vert[1:, :] > vert[:-1, :]).ravel()))
        thumb = np.asarray(rgb.resize((32, 32), Image.Resampling.LANCZOS), dtype=np.int16)
        gray = np.asarray(gray.resize((96, 96), Image.Resampling.LANCZOS), dtype=np.float32)
        gradient = np.stack(np.gradient(gray), axis=-1)
    return sha256(path), pixel_hash, int.from_bytes(np.packbits(bits).tobytes()), thumb, gradient


def gradient_match(a, b):
    """Confronta i gradienti in quattro quadranti interni con uno spostamento comune."""
    blocks = [(16, 16), (16, 48), (48, 16), (48, 48)]

    def normalized_blocks(image, dy, dx):
        windows = np.stack([image[y + dy:y + dy + 32, x + dx:x + dx + 32].ravel()
                            for y, x in blocks])
        windows -= windows.mean(axis=1, keepdims=True)
        norms = np.linalg.norm(windows, axis=1, keepdims=True)
        return windows / np.maximum(norms, np.finfo(np.float32).eps)

    reference = normalized_blocks(a, 0, 0)
    best = 0.0
    for dy in range(-GRADIENT_SHIFT, GRADIENT_SHIFT + 1):
        for dx in range(-GRADIENT_SHIFT, GRADIENT_SHIFT + 1):
            scores = (reference * normalized_blocks(b, dy, dx)).sum(axis=1)
            # Il secondo valore più basso richiede accordo in almeno tre quadranti.
            best = max(best, float(np.sort(scores)[1]))
    return best


def audit_duplicates(dataset, rows):
    prints = [fingerprint(originals(dataset, row)) for row in rows]
    pairs = defaultdict(Counter)
    cross = []
    for (a, fa), (b, fb) in combinations(zip(rows, prints), 2):
        digest_a, pixels_a, dhash_a, thumbnail_a, gradient_a = fa
        digest_b, pixels_b, dhash_b, thumbnail_b, gradient_b = fb
        key = "/".join(sorted((a["split"], b["split"])))
        hamming = (dhash_a ^ dhash_b).bit_count()
        mae = float(np.abs(thumbnail_a - thumbnail_b).mean())
        exact_jpeg = digest_a == digest_b
        exact_pixels = pixels_a == pixels_b
        flagged = exact_jpeg or exact_pixels or hamming <= MAX_HAMMING or mae <= MAX_RGB_MAE
        group = pairs[key]
        group["pairs"] += 1
        group["exact_jpeg"] += exact_jpeg
        group["exact_pixels"] += exact_pixels
        group["candidates"] += flagged
        group["min_hamming"] = min(group.get("min_hamming", 128), hamming)
        group["min_rgb_mae"] = min(group.get("min_rgb_mae", 255.0), mae)
        if flagged and a["split"] != b["split"]:
            structural = max(gradient_match(gradient_a, gradient_b), gradient_match(gradient_b, gradient_a))
            confirmed = exact_jpeg or exact_pixels or mae <= MAX_RGB_MAE or structural >= MIN_GRADIENT_MATCH
            group["corroborated"] += confirmed
            cross.append({"ids": [a["sample_id"], b["sample_id"]], "splits": key,
                          "exact_jpeg": exact_jpeg, "exact_pixels": exact_pixels,
                          "hamming": hamming, "rgb_mae": mae,
                          "gradient_match": structural, "corroborated": confirmed})
    return {"status": "REVIEW_REQUIRED" if any(r["corroborated"] for r in cross) else "PASSED",
            "images": dict(Counter(r["split"] for r in rows)),
            "criteria": {"dhash_lanczos_max_hamming_of_128": MAX_HAMMING,
                         "rgb_32x32_lanczos_max_mae_of_255": MAX_RGB_MAE,
                         "candidate_rule": "exact_jpeg OR exact_pixels OR dhash OR rgb_mae",
                         "confirmation_rule": "exact_jpeg OR exact_pixels OR rgb_mae OR gradient_match",
                         "gradient_size": 96, "gradient_max_translation": GRADIENT_SHIFT,
                         "gradient_min_correlation_in_at_least_three_quadrants": MIN_GRADIENT_MATCH},
            "pairs_by_split": dict(sorted(pairs.items())), "cross_split_candidates": cross,
            "test_annotations_used": 0, "test_previews_written": 0}


def choose_overlays(review):
    domains = defaultdict(list)
    for row in review:
        domains[row["site"], row["camera"]].append(row)
    chosen = []
    for domain, eligible in sorted(domains.items()):
        candidates = sorted(eligible, key=lambda row: hashlib.sha256(
            ("p12-day4:42:" + row["sample_id"]).encode("ascii")).digest())
        for feature in (
            lambda r: "rov_cable" in r["category_names"].split(";"),
            lambda r: "cable_metal" in r["category_names"].split(";"),
            lambda r: r["conflict_pixels"] > 0,
            lambda r: r["valid_bio_pixels"] > 0 and r["valid_debris_pixels"] > 0,
        ):
            match = next((r for r in candidates if feature(r)), None)
            if match:
                chosen.append(match)
                candidates.remove(match)
        count = sum((r["site"], r["camera"]) == domain for r in chosen)
        chosen.extend(candidates[:4 - count])
    if len(chosen) != 20:
        raise ValueError("Attesi 20 overlay distribuiti fra i cinque domini.")
    return chosen


def write_sample(package, dataset, row, info, annotations, mapping, categories):
    sid, split = row["sample_id"], row["split"]
    source_path = originals(dataset, row)
    with Image.open(source_path) as image:
        if (image.mode != "RGB" or image.size != (info["width"], info["height"])
                or source_path.name != info["file_name"]):
            raise ValueError(f"JPEG incoerente con COCO: {sid}")
        masks = rasterize_groups(annotations, mapping, image.height, image.width)
        total_pixels = image.height * image.width
    entry = dict(row, path=f"data/{split}/{sid}.jpg", label_path="data/annotations.json")
    shutil.copyfile(source_path, package / entry["path"])
    for name, mask in masks.items():
        path = f"data/{split}/{sid}_{name}.png"
        Image.fromarray(mask).save(package / path)
        with Image.open(package / path) as stored:
            if stored.mode != "L" or not np.array_equal(np.asarray(stored), mask):
                raise ValueError(f"PNG diverso dalla rasterizzazione originale: {sid}/{name}")
        entry[FIELDS[name]] = path
    review = {k: row[k] for k in ("sample_id", "site", "camera", "split")}
    review.update(category_names=";".join(sorted({categories[a["category_id"]] for a in annotations})),
                  annotations=len(annotations), total_pixels=total_pixels,
                  valid_pixels=int(masks["valid"].sum()),
                  conflict_pixels=int(masks["conflict"].sum()))
    for name, key in (("target", "debris"), ("bio", "bio"), ("robot", "robot")):
        review[f"valid_{key}_pixels"] = int((masks[name] & masks["valid"]).sum())
    return entry, review


def write_previews(output, package, manifest, selected):
    previews = output / "anteprime"
    previews.mkdir()
    panels = []
    for row in selected:
        entry = manifest[row["sample_id"]]
        masks = {}
        for name, field in FIELDS.items():
            with Image.open(package / entry[field]) as mask:
                masks[name] = np.asarray(mask)
        with Image.open(package / entry["path"]) as rgb:
            panel = make_panel(rgb, masks, entry, row["category_names"].split(";"))
        panel.save(previews / f"{row['sample_id']}.jpg", quality=92)
        panels.append(panel)
    for start in range(0, len(panels), 4):
        sheet = Image.new("RGB", (1800, 1680), "white")
        for index, panel in enumerate(panels[start:start + 4]):
            sheet.paste(panel, (0, index * 420))
        sheet.save(previews / f"tavola-{start // 4 + 1:02d}.jpg", quality=92)
    save_csv(output / "selezione-overlay.csv", selected)


def write_archive(output, package):
    receipt = {p.relative_to(package).as_posix(): sha256(p)
               for p in sorted(package.rglob("*")) if p.is_file()}
    save_json(package / "receipt.json", receipt)
    archive = output / "pacchetto-sviluppo-p12-cpu-v1.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in sorted(receipt.keys() | {"receipt.json"}):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            z.writestr(info, (package / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    digest = sha256(archive)
    archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return {"name": archive.name, "sha256": digest, "bytes": archive.stat().st_size,
            "receipt_files": len(receipt), "manifest_sha256": receipt["manifest.csv"],
            "receipt_sha256": sha256(package / "receipt.json")}


def prepare(output, dataset, development, selection, baseline):
    source = dataset / "dataset.json"
    check_source(source, selection["source_json_sha256"])
    taxonomy_path = EVIDENCE / "giorno-01-tassonomia.json"
    check_source(taxonomy_path, selection["taxonomy_lf_sha256"], normalize_newlines=True)
    taxonomy = json.loads(taxonomy_path.read_text(encoding="utf-8"))
    mapping = {c["id"]: c["p12_group"] for c in taxonomy["categories"]}
    coco = json.loads(source.read_text(encoding="utf-8"))
    categories = {c["id"]: c["name"] for c in coco["categories"]}
    if categories != {c["id"]: c["name"] for c in taxonomy["categories"]}:
        raise ValueError("Tassonomia diversa dal COCO.")
    ids = {int(r["source_image_id"]) for r in development}
    annotations = defaultdict(list)
    for ann in coco["annotations"]:
        if ann["image_id"] in ids:
            annotations[ann["image_id"]].append(ann)
    images = {im["id"]: im for im in coco["images"] if im["id"] in ids}
    package = output / "pacchetto"
    for split in ("train", "val"):
        (package / "data" / split).mkdir(parents=True)
    manifest, review = [], []
    for row in development:
        i = int(row["source_image_id"])
        entry, metrics = write_sample(package, dataset, row, images[i], annotations[i], mapping, categories)
        manifest.append(entry)
        review.append(metrics)
    save_csv(package / "manifest.csv", manifest)
    save_json(package / "data/annotations.json",
              {"images": list(images.values()), "annotations": [a for group in annotations.values() for a in group],
               "categories": coco["categories"]})
    shutil.copyfile(taxonomy_path, package / "taxonomy.json")
    (package / "ATTRIBUZIONE.txt").write_text(
        "SeaClear Marine Debris Detection & Segmentation Dataset, 2024.\n"
        "Antun Duras, Athina Ilioudi, Ben Wolf, Ivana Palunko, Bart De Schutter.\n"
        "Fonte: https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1\n"
        "Licenza: CC BY 4.0 https://creativecommons.org/licenses/by/4.0/\n"
        "Derivati: COCO filtrato, conversione dei gruppi in PNG binari e maschere di validità.\n",
        encoding="utf-8", newline="\n")
    stats = {}
    for split in ("train", "val"):
        rows = [r for r in review if r["split"] == split]
        loader = PilotDataset(package / "manifest.csv", split=split, size=baseline["size"],
                              mean=baseline["mean"], std=baseline["std"])
        size = baseline["size"]
        resized_support = 0
        for index, row in enumerate(rows):
            sample = loader[index]
            left, top, right, bottom = sample["padding_ltrb"]
            inside = np.s_[top:size - bottom, left:size - right]
            valid = sample["valid"]
            if (sample["sample_id"] != row["sample_id"] or not np.isfinite(sample["image"]).all()
                    or not valid.any() or valid.sum() != valid[inside].sum()):
                raise ValueError(f"Geometria, normalizzazione o validità errata: {row['sample_id']}")
            resized_support += int(valid.sum())
        stats[split] = {k: sum(r[k] for r in rows) for k in (
            "annotations", "total_pixels", "valid_pixels", "valid_debris_pixels",
            "valid_bio_pixels", "valid_robot_pixels", "conflict_pixels")}
        stats[split].update(images=len(rows), masks=len(rows) * len(FIELDS),
                            resized_valid_pixels=resized_support,
                            images_without_valid_debris=sum(r["valid_debris_pixels"] == 0 for r in rows))
    selected = choose_overlays(review)
    write_previews(output, package, {r["sample_id"]: r for r in manifest}, selected)
    return stats, write_archive(output, package)


def run(dataset, output):
    dataset, output = dataset.resolve(), output.resolve()
    if not output.is_relative_to((ROOT / "outputs").resolve()) or output.is_relative_to(dataset):
        raise ValueError("Scegliere una cartella nuova in outputs/, esterna al dataset.")
    if output.exists():
        raise FileExistsError(output)
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    development, test, checksums = checked_manifests(selection, baseline)
    duplicates = audit_duplicates(dataset, development + test)
    if duplicates["status"] != "PASSED":
        print(json.dumps([r for r in duplicates["cross_split_candidates"] if r["corroborated"]], indent=2))
        raise ValueError("Candidati fra split: controllo di contaminazione da risolvere prima del pacchetto.")
    with TemporaryDirectory(prefix="day4-", dir=ROOT / "outputs") as scratch:
        staging = Path(scratch) / "risultati"
        staging.mkdir()
        stats, archive = prepare(staging, dataset, development, selection, baseline)
        report = {"selection_id": selection["selection_id"], "frozen_manifests_sha256": checksums,
                  "source_json_sha256": selection["source_json_sha256"],
                  "validity_policy": VALIDITY_POLICY, "stats": stats, "duplicates": duplicates,
                  "overlay_candidates": 20, "archive": archive,
                  "versions": {p: version(p) for p in ("numpy", "pillow", "pycocotools")},
                  "optimizer_updates": 0}
        save_json(staging / "rapporto.json", report)
        staging.rename(output)
    print(json.dumps({"stats": stats, "duplicates": duplicates["status"], "archive": archive}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, default=ROOT / "Seaclear Marine Debris Dataset")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/giorno-04-sviluppo")
    args = parser.parse_args()
    run(args.dataset_root, args.output)
