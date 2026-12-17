"""Valuta gli export congelati A/B/C e prepara una galleria riproducibile."""

import argparse
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pycocotools import mask as coco_mask

from evaluate_day6_domains import BANDS, ROOT, save_json, save_table, sum_domains, sum_sizes, verified_file
from prepare_day4_development import read_csv
from prepare_lokrum_masks import DEFAULT_ACCESS, PROTOCOL, REGISTRATION, verify_access
from review_day5_raw import load_json, read_index, sha256
from seaclear.data import read_sample, relative_file
from seaclear.evaluate import binary_counts, original_probability, scores
from seaclear.reliability import binary_entropy, coverage_row, rank_uncertainty
from select_day3_sample import check_source


REFERENCE = "ALL_DEBRIS"
GALLERY_METHODS = ("A_RAW", "B_ENHANCED", "C_MEAN")
EVIDENCE = ROOT / "Documenti/evidenze/emilio"
GROUPS = ("bio", "robot")
MASK_FIELDS = ("path", "mask_path", "valid_path", "bio_path", "robot_path", "conflict_path")
COLORS = ((80, 90, 100), (243, 163, 57), (55, 162, 134), (226, 75, 120), (99, 169, 241))


def assessment_inputs(args):
    registration = load_json(REGISTRATION)
    check_source(PROTOCOL, registration["protocol_sha256_LF"], normalize_newlines=True)
    protocol = load_json(PROTOCOL)
    for path, digest in protocol["source_sha256_LF"].items():
        check_source(relative_file(ROOT, path), digest, normalize_newlines=True)
    report = load_json(args.predictions / "report.json")
    if report["status"] != "PASSED" or report["device"] != protocol["proposed_official_inference_device"]:
        raise ValueError("Attesa una predizione completa sul dispositivo congelato.")
    if report["optimizer_updates"] != 0:
        raise ValueError("L'export deve provenire da sola inferenza.")
    root = args.data_root
    rgb_manifest = args.rgb_manifest or root / "manifest-rgb.csv"
    if report["manifest_sha256"] != sha256(rgb_manifest):
        raise ValueError("Il rapporto non corrisponde al manifest RGB.")
    receipt = root / "receipt.json"
    if args.split == "test":
        access, _ = verify_access(DEFAULT_ACCESS)
        if (report.get("scope") == "development_only" or report.get("Lokrum_opened") is False
                or report.get("campaign_id", access["campaign_id"]) != access["campaign_id"]):
            raise ValueError("Serve l'export della campagna Lokrum registrata.")
        expected = load_json(EVIDENCE / "giorno-11-maschere-lokrum.json")["evaluation_archive"]
        archive = args.data_archive or ROOT / "outputs" / access["campaign_id"] / expected["name"]
        check_source(archive, expected["sha256"])
        with zipfile.ZipFile(archive) as source:
            if source.read("receipt.json") != receipt.read_bytes():
                raise ValueError("Il pacchetto valutato è diverso dalla consegna Lokrum verificata.")
        if sha256(rgb_manifest) != load_json(receipt)["manifest-rgb.csv"]:
            raise ValueError("Il manifest RGB non corrisponde alla consegna Lokrum.")
    else:
        check_source(receipt, protocol["data"]["development_receipt_sha256"])
    hashes = load_json(receipt)
    rows = [r for r in read_csv(verified_file(root, "manifest.csv", hashes)) if r["split"] == args.split]
    rgb_rows = read_csv(rgb_manifest)
    site = "Lokrum" if args.split == "test" else "Slano"
    ids = {r["sample_id"] for r in rows}
    if (len(rows) != protocol["data"]["split_counts"][args.split] or len(rows) != len(ids)
            or len(rgb_rows) != len(ids) or {r["sample_id"] for r in rgb_rows} != ids
            or any(r["site"] != site or r["split"] != args.split for r in rgb_rows)
            or any(r["site"] != site or r["validity_policy"] != protocol["data"]["validity_policy"] for r in rows)):
        raise ValueError("Manifest valutazione e manifest RGB devono coprire lo stesso split congelato.")
    by_id = {r["sample_id"]: r for r in rgb_rows}
    if any(by_id[r["sample_id"]]["sha256"] != hashes[r["path"]] for r in rows):
        raise ValueError("Il manifest di inferenza deve usare gli stessi RGB del riferimento.")
    return protocol, report, rows, hashes


def prediction_records(root, protocol, report, ids):
    result = {}
    for method, spec in protocol["operative_methods"].items():
        checkpoint = spec["checkpoint"]
        model = report["models"][checkpoint]
        export = model["export"]
        if (model["checkpoint_sha256"] != protocol["checkpoints"][checkpoint]["checkpoint_best_sha256"]
                or model["selected_epoch"] != spec["epoch"]):
            raise ValueError(f"Checkpoint o epoca diversi per {method}.")
        if checkpoint == "C_SHARED":
            if export["fusion"] != "float32_probability_mean_at_model_resolution_before_reprojection":
                raise ValueError("Fusione C diversa dal congelamento.")
            export = export["views"][method]
        index = read_index(root / method / "index.csv")
        geometry = {r["sample_id"]: r for r in export["geometry"]}
        if (set(index) != ids or len(set(index.values())) != len(ids)
                or set(geometry) != ids or len(export["geometry"]) != len(ids)
                or export["samples"] != len(ids) or export["threshold"] != spec["threshold"]):
            raise ValueError(f"ID, geometria o soglia diversi per {method}.")
        result[method] = {"threshold": spec["threshold"], "index": index, "geometry": geometry}
    return result


def load_predictions(root, records, sid, width, height, size):
    scale = size / max(width, height)
    w, h = max(1, round(width * scale)), max(1, round(height * scale))
    left, top = (size - w) // 2, (size - h) // 2
    padding = [left, top, size - w - left, size - h - top]
    geometry = ([height, width], [h, w], padding)
    probabilities, predictions, maps = {}, {}, {}
    for method, info in records.items():
        meta = info["geometry"][sid]
        if (tuple(meta[k] for k in ("original_hw", "resized_hw", "padding_ltrb")) != geometry
                or meta["probability_shape"] != [size, size]):
            raise ValueError(f"Letterbox diverso da quello congelato per {method}/{sid}.")
        p = np.load(relative_file(root / method, info["index"][sid]), allow_pickle=False)
        if p.dtype != np.float32 or p.shape != (size, size):
            raise ValueError(f"Mappa nel formato inatteso per {method}/{sid}.")
        maps[method] = p
        probabilities[method] = original_probability(p, *geometry, size)
        predictions[method] = probabilities[method] >= info["threshold"]
        with Image.open(relative_file(root / method, meta["mask_path"])) as png:
            if png.mode != "L" or not np.array_equal(np.asarray(png), predictions[method]):
                raise ValueError(f"PNG diverso dalla soglia congelata per {method}/{sid}.")
    if not np.array_equal(maps["C_MEAN"], (maps["C_RAW"] + maps["C_ENHANCED"]) * np.float32(.5)):
        raise ValueError(f"Media C non esatta nel letterbox per {sid}.")
    return probabilities, predictions


def debris_index(root, rows, hashes):
    labels = {r["label_path"] for r in rows}
    if len(labels) != 1:
        raise ValueError("Atteso un unico COCO verificato.")
    coco = load_json(verified_file(root, labels.pop(), hashes))
    taxonomy = load_json(verified_file(root, "taxonomy.json", hashes))
    debris = {c["id"] for c in taxonomy["categories"] if c["p12_group"] == "debris"}
    sizes = {i["id"]: (i["height"], i["width"]) for i in coco["images"]}
    selected = {int(r["source_image_id"]) for r in rows}
    if not selected <= sizes.keys():
        raise ValueError("Mancano ID COCO dello split.")
    instances = defaultdict(list)
    for ann in coco["annotations"]:
        image_id = ann["image_id"]
        if image_id in selected and ann["category_id"] in debris:
            h, w = sizes[image_id]
            rle = coco_mask.merge(coco_mask.frPyObjects(ann["segmentation"], h, w))
            instances[image_id].append(rle)
    return instances


def fixed_reliability(flags, score_parts, frozen):
    errors, debris, bio = [np.concatenate(flags[k]) for k in ("error", "debris", "bio")]
    totals = (errors.size, int(errors.sum()), int(debris.sum()), int(bio.sum()), int((errors & bio).sum()))
    if totals[0] == 0:
        return [], []
    coverages = tuple(i / 100 for i in range(1, 101))
    target = frozen["slano_target_coverage"]
    summaries, curves = [], []
    for name, cutoff in frozen["max_retained_scores_from_slano"].items():
        values = np.concatenate(score_parts[name])
        stats, rows, _ = rank_uncertainty(values, errors, debris, bio, coverages, 1.0)
        kept = values <= cutoff
        counts = tuple(int(mask.sum()) for mask in (kept, kept & errors, kept & debris, kept & bio, kept & bio & errors))
        summaries.append({"indicator": name, **stats, **coverage_row(target, counts, totals), "slano_cutoff": cutoff})
        curves.extend({"indicator": name, **row} for row in rows)
    random = [coverage_row(c, np.asarray(totals) * c, totals) for c in coverages]
    prevalence = totals[1] / totals[0]
    summaries.append({"indicator": "casuale_atteso", "auroc": .5 if 0 < totals[1] < totals[0] else None,
                      "average_precision": prevalence if totals[1] else None, "aurc": prevalence,
                      **coverage_row(target, np.asarray(totals) * target, totals), "slano_cutoff": None})
    curves.extend({"indicator": "casuale_atteso", **row} for row in random)
    return summaries, curves


def calculate(args, protocol, rows, hashes, records):
    methods = (*records, REFERENCE)
    instances = debris_index(args.data_root, rows, hashes)
    bands = protocol["scoring"]["size_bands"]["cutoffs_relative"]
    buckets = {m: defaultdict(list) for m in methods}
    sizes = {m: defaultdict(list) for m in methods}
    homogeneous = {m: defaultdict(list) for m in methods}
    flags, uncertainty = defaultdict(list), defaultdict(list)
    per_image = []
    size = load_json(ROOT / "configs/inference_development.json")["size"]
    beta = np.float32(protocol["optional_extension_proposal"]["combination_entropy_weight"])
    for row in rows:
        sid = row["sample_id"]
        for field in MASK_FIELDS:
            verified_file(args.data_root, row[field], hashes)
        rgb, images = read_sample(args.data_root, row)
        masks = {k: np.asarray(v, dtype=bool) for k, v in images.items()}
        valid, target = masks["valid"], masks["target"]
        probabilities, predictions = load_predictions(args.predictions, records, sid, *rgb.size, size)
        predictions[REFERENCE] = np.broadcast_to(True, valid.shape)
        negative = {g: masks[g] & valid for g in GROUPS}
        y = target[valid][None, :]
        valid_support = np.ones_like(y)
        per_method = {}
        for method, pred in predictions.items():
            counts = binary_counts(pred[valid][None, :], y, valid_support)
            frame = {"counts": counts, "negatives": {g: (int(pred[m].sum()), int(m.sum())) for g, m in negative.items()},
                     "bio_robot_overlap": int((negative["bio"] & negative["robot"]).sum())}
            for level, key in (("totale", "tutte"), ("telecamera", row["camera"]), ("gruppo", row["group_id"])):
                buckets[method][level, row["site"], key].append(frame)
            per_method[method] = {**scores(counts), **{f"{g}_fp": frame["negatives"][g][0] for g in GROUPS}}
        present, eligible = set(), False
        for rle in instances[int(row["source_image_id"])]:
            area = int(coco_mask.area(rle))
            if not area:
                continue
            mask = coco_mask.decode(rle).astype(bool)
            if mask.shape != target.shape or (mask & ~target).any():
                raise ValueError(f"Istanza incoerente con il target per {sid}.")
            band = BANDS[bisect_left(bands, area / mask.size)]
            support = mask & valid
            n = int(support.sum())
            present.add(band)
            eligible |= bool(n)
            for method, pred in predictions.items():
                sizes[method][band].append((n, int(pred[support].sum())))
        if eligible and len(present) == 1:
            band = next(iter(present))
            for method in methods:
                homogeneous[method][band].append(per_method[method])
        for method, item in per_method.items():
            per_image.append({"sample_id": sid, "camera": row["camera"], "method": method,
                              **item, **{f"{g}_support": int(m.sum()) for g, m in negative.items()}})
        mean = probabilities["C_MEAN"][valid]
        h = binary_entropy(mean)
        d = np.abs(probabilities["C_RAW"][valid] - probabilities["C_ENHANCED"][valid])
        combined = beta * h + (np.float32(1) - beta) * d
        for key, values in (("entropia", h), ("disaccordo", d), ("combinato", combined)):
            uncertainty[key].append(values)
        for key, values in (("error", predictions["C_MEAN"][valid] != target[valid]),
                            ("debris", target[valid]), ("bio", negative["bio"][valid])):
            flags[key].append(values)
    domains, dimensions = [], []
    for method in methods:
        threshold = records.get(method, {}).get("threshold")
        domains.extend(sum_domains(method, threshold, args.split, buckets[method]))
        dimensions.extend(sum_sizes(method, threshold, args.split, sizes[method], homogeneous[method]))
    return domains, dimensions, per_image, fixed_reliability(flags, uncertainty, protocol["optional_extension_proposal"])


def select_cases(per_image):
    frames = defaultdict(dict)
    for row in per_image:
        frames[row["sample_id"]][row["method"]] = row

    def delta(m):
        a, b = m["A_RAW"]["iou"], m["B_ENHANCED"]["iou"]
        return b - a if a is not None and b is not None else 0

    rules = [("B migliora rispetto ad A", delta), ("B peggiora rispetto ad A", lambda m: -delta(m)),
             ("Rifiuti persi", lambda m: max(m[k]["fn"] for k in GALLERY_METHODS)),
             ("Rifiuti recuperati", lambda m: max(m[k]["tp"] for k in GALLERY_METHODS))]
    for group in GROUPS:
        def fp(m, group=group):
            return max(m[k][f"{group}_fp"] for k in GALLERY_METHODS)

        def correct(m, group=group):
            return max(m[k][f"{group}_support"] - m[k][f"{group}_fp"] for k in GALLERY_METHODS)

        rules.append((f"Falsi positivi {group}", fp) if any(fp(m) for m in frames.values())
                     else (f"Negativi {group} corretti", correct))
    selected = {}
    for label, key in rules:
        ranked = sorted(((-key(m), sid) for sid, m in frames.items() if sid not in selected and key(m) > 0))
        if ranked:
            selected[ranked[0][1]] = label
    return selected


def state_image(target, valid, prediction=None):
    states = np.zeros(target.shape, dtype=np.uint8)
    states[valid & target] = 1
    states[valid & ~target] = 2
    if prediction is not None:
        states[valid & ~target & prediction] = 3
        states[valid & target & ~prediction] = 4
    return Image.fromarray(np.asarray(COLORS, dtype=np.uint8)[states])


def draw_gallery(args, rows, records, selected, output):
    if not selected:
        return
    font = ImageFont.load_default(size=20)
    width, height, pitch = 304, 171, 224
    board = Image.new("RGB", (1600, 100 + len(selected)*pitch), "white")
    draw = ImageDraw.Draw(board)
    draw.text((20, 12), f"{rows[0]['site']} · Casi selezionati con regole fisse", font=font, fill="#192735")
    for col, title in enumerate(("RGB", "Riferimento", *GALLERY_METHODS)):
        draw.text((20 + col*314, 47), title, font=font, fill="#192735")
    by_id = {r["sample_id"]: r for r in rows}
    size = load_json(ROOT / "configs/inference_development.json")["size"]
    for i, (sid, title) in enumerate(selected.items()):
        row = by_id[sid]
        rgb, images = read_sample(args.data_root, row)
        target, valid = (np.asarray(images[k], dtype=bool) for k in ("target", "valid"))
        _, predicted = load_predictions(args.predictions, records, sid, *rgb.size, size)
        y = 80 + i*pitch
        draw.text((20, y), f"{sid} · {row['camera']} · {title}", font=font, fill="#192735")
        views = (rgb, state_image(target, valid), *(state_image(target, valid, predicted[m]) for m in GALLERY_METHODS))
        for col, view in enumerate(views):
            board.paste(view.resize((width, height), Image.Resampling.BILINEAR if col == 0
                                    else Image.Resampling.NEAREST), (20 + col*314, y+31))
    for i, (color, label) in enumerate(zip(COLORS, ("Ignorato", "Rifiuto", "Negativo", "Falso positivo", "Falso negativo"))):
        x, y = 20 + i*314, board.height-36
        draw.rectangle((x, y, x+14, y+14), fill=color)
        draw.text((x+22, y-3), label, font=ImageFont.load_default(size=16), fill="#192735")
    board.save(output, quality=91)


def run(args):
    output = args.output.resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una destinazione nuova in outputs/.")
    protocol, report, rows, hashes = assessment_inputs(args)
    records = prediction_records(args.predictions, protocol, report, {r["sample_id"] for r in rows})
    domains, dimensions, per_image, (summary, curve) = calculate(args, protocol, rows, hashes, records)
    selected = select_cases(per_image)
    overall = [r for r in domains if r["level"] == "totale"]
    iou = {r["method"]: r["iou"] for r in overall}
    delta = (100 * (iou["B_ENHANCED"] - iou["A_RAW"])
             if all(iou[m] is not None for m in ("A_RAW", "B_ENHANCED")) else None)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="day12-", dir=output.parent) as temp:
        stage = Path(temp) / "risultati"
        stage.mkdir()
        for name, table in (("globali", overall), ("domini", domains), ("dimensioni", dimensions),
                            ("per-immagine", per_image), ("q3-sintesi", summary), ("q3-curve", curve)):
            if table:
                save_table(stage / f"{name}.csv", table)
        draw_gallery(args, rows, records, selected, stage / "galleria.jpg")
        save_json(stage / "rapporto.json", {"status": "PASSED", "split": args.split, "site": rows[0]["site"],
                  "images": len(rows), "freeze_id": protocol["freeze_id"], "q3_evaluable": bool(summary),
                  "iou_B_minus_A_pp": delta, "gallery": selected, "optimizer_updates": 0,
                  "prediction_input_manifest_sha256": report["manifest_sha256"],
                  "prediction_report_sha256": sha256(args.predictions / "report.json"),
                  "evaluation_script_sha256": sha256(Path(__file__))})
        stage.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("val", "test"), required=True)
    for name in ("data-root", "predictions", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--rgb-manifest", type=Path)
    parser.add_argument("--data-archive", type=Path)
    run(parser.parse_args())
