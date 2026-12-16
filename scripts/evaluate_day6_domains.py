"""Congela le fasce delle istanze su Bistrina e valuta A o B su Slano."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from math import ceil, isfinite
from pathlib import Path
from statistics import mean, median

import numpy as np
from pycocotools import mask as coco_mask

from prepare_pilot import ROOT, save_json
from review_day5_raw import load_json, read_index, sha256
from seaclear.data import PilotDataset, read_sample, relative_file
from seaclear.evaluate import binary_counts, original_probability, scores


BANDS = ("piccola", "media", "grande")
NEGATIVE_GROUPS = ("bio", "robot")
COUNT_FIELDS = ("tp", "fp", "fn", "tn")
EVIDENCE = ROOT / "Documenti/evidenze/emilio"
BASELINE = ROOT / "configs/baseline_ab_cpu.json"


def verified_file(root, name, receipt):
    path = relative_file(root, name)
    if sha256(path) != receipt[name]:
        raise ValueError(f"File diverso dalla ricevuta di sviluppo: {name}")
    return path


def development(root):
    config = load_json(BASELINE)
    archived = load_json(EVIDENCE / "giorno-04-verifica-sviluppo.json")["archive"]
    manifest = root / "manifest.csv"
    receipt = root / "receipt.json"
    if sha256(manifest) != archived["manifest_sha256"] or sha256(receipt) != archived["receipt_sha256"]:
        raise ValueError("Il pacchetto non corrisponde allo sviluppo congelato.")
    hashes = load_json(receipt)
    datasets = {s: PilotDataset(manifest, split=s, size=config["size"],
                               mean=config["mean"], std=config["std"]) for s in ("train", "val")}
    rows = [r for ds in datasets.values() for r in ds.rows]
    sizes = {s: len(ds) for s, ds in datasets.items()}
    if sizes != config["development_counts"]:
        raise ValueError("Conteggi diversi da quelli congelati.")
    labels = {r["label_path"] for r in rows}
    if len(labels) != 1:
        raise ValueError("Attesa un'unica fonte COCO filtrata.")
    label = labels.pop()
    coco = load_json(verified_file(root, label, hashes))
    taxonomy = load_json(verified_file(root, "taxonomy.json", hashes))
    categories = {c["id"]: c["p12_group"] for c in taxonomy["categories"]}
    images = {i["id"]: (i["height"], i["width"]) for i in coco["images"]}
    if set(images) != {int(r["source_image_id"]) for r in rows}:
        raise ValueError("IDs COCO diversi dal manifest.")
    debris = defaultdict(list)
    for annotation in coco["annotations"]:
        image_id = annotation["image_id"]
        if image_id not in images:
            raise ValueError("Annotazione fuori dallo sviluppo.")
        if categories[annotation["category_id"]] == "debris":
            h, w = images[image_id]
            rle = coco_mask.merge(coco_mask.frPyObjects(annotation["segmentation"], h, w))
            area = int(coco_mask.area(rle))
            debris[image_id].append((area, rle))
    return config, datasets, images, debris, hashes, label


def calibration(config, train, images, debris, receipt, label):
    fractions = []
    empty = 0
    for row in train.rows:
        image_id = int(row["source_image_id"])
        h, w = images[image_id]
        for area, _ in debris[image_id]:
            if area:
                fractions.append(area / (h * w))
            else:
                empty += 1
    fractions.sort()
    if len(fractions) < 3:
        raise ValueError("Servono almeno tre istanze rasterizzate di training.")
    ranks = [ceil(len(fractions) * i / 3) for i in (1, 2)]
    cuts = [fractions[r - 1] for r in ranks]
    if cuts[0] >= cuts[1]:
        raise ValueError("I terzili di training non distinguono tre fasce.")
    occupancy = Counter(BANDS[bisect_left(cuts, fraction)] for fraction in fractions)
    return {"selection_id": config["selection_id"], "fit_split": "train", "fit_site": "Bistrina",
            "images": len(train), "metric": "rasterized_debris_instance_pixels / original_frame_pixels",
            "rule": "nearest_rank_tertiles_with_upper_bound_inclusive",
            "nonempty_instances": len(fractions), "empty_rasterized_instances": empty,
            "tertile_ranks_one_based": ranks, "cutoffs_relative": cuts,
            "training_instances_by_band": {b: occupancy[b] for b in BANDS},
            "transport_manifest_sha256": receipt["manifest.csv"], "annotations_sha256": receipt[label],
            "taxonomy_sha256": receipt["taxonomy.json"]}


def instance_rows(instances, prediction, target, valid, cutoffs):
    rows = []
    empty = 0
    for area, rle in instances:
        if area == 0:
            empty += 1
            continue
        mask = coco_mask.decode(rle).astype(bool)
        if (mask & ~target).any():
            raise ValueError("Istanza di rifiuto fuori dalla maschera target.")
        support = mask & valid
        eligible = int(support.sum())
        correct = int(prediction[support].sum())
        band = BANDS[bisect_left(cutoffs, area / mask.size)]
        rows.append((band, eligible, correct))
    return rows, empty


def sum_domains(method, threshold, scope, buckets):
    rows = []
    for (level, site, key), frames in sorted(buckets.items()):
        totals = {k: sum(f["counts"][k] for f in frames) for k in COUNT_FIELDS}
        row = {"method": method, "threshold": threshold, "split": scope, "level": level,
               "site": site, "group_or_camera": key, "images": len(frames), **scores(totals)}
        row["reference_iou_all_debris"] = (totals["tp"] + totals["fn"]) / row["valid_pixels"] if row["valid_pixels"] else None
        row["bio_robot_overlap_valid"] = sum(f["bio_robot_overlap"] for f in frames)
        for group in NEGATIVE_GROUPS:
            fp = sum(f["negatives"][group][0] for f in frames)
            support = sum(f["negatives"][group][1] for f in frames)
            row.update({f"{group}_fp": fp, f"{group}_valid": support,
                        f"{group}_fp_rate": fp / support if support else None})
        rows.append(row)
    return rows


def sum_sizes(method, threshold, scope, sizes, homogeneous):
    rows = []
    for band in BANDS:
        observations = sizes.get(band, ())
        recall = [hits / support for support, hits in observations if support]
        frames = homogeneous.get(band, ())
        subset = scores({k: sum(f[k] for f in frames) for k in COUNT_FIELDS})
        rows.append({"method": method, "threshold": threshold, "split": scope, "band": band,
                     "rasterized_instances": len(observations), "instances_valid_for_recall": len(recall),
                     "instances_without_valid_pixels": len(observations) - len(recall),
                     "valid_instance_pixels": sum(p for p, _ in observations),
                     "recovered_instance_pixels": sum(p for _, p in observations),
                     "mean_instance_recall": mean(recall) if recall else None,
                     "median_instance_recall": median(recall) if recall else None,
                     "single_band_images": len(frames), "single_band_valid_pixels": subset["valid_pixels"],
                     "single_band_tp": subset["tp"], "single_band_fp": subset["fp"],
                     "single_band_fn": subset["fn"], "single_band_tn": subset["tn"],
                     "single_band_iou": subset["iou"], "single_band_dice": subset["dice"]})
    return rows


def evaluate(args, dataset, debris, hashes, frozen):
    index = read_index(args.predictions_index)
    if set(index) != {r["sample_id"] for r in dataset.rows}:
        raise ValueError("L'indice deve contenere tutte e sole le predizioni di Slano.")
    if not isfinite(args.threshold) or not 0 <= args.threshold <= 1:
        raise ValueError("Soglia di validation fuori [0,1].")
    buckets = defaultdict(list)
    sizes = defaultdict(list)
    homogeneous = defaultdict(list)
    excluded = Counter(instances_empty_after_rasterization=0, images_multiple_bands=0,
                       images_without_eligible_instances=0)
    prediction_hashes = {}
    for i, row in enumerate(dataset.rows):
        for field in ("path", "mask_path", "valid_path", "bio_path", "robot_path"):
            verified_file(dataset.root, row[field], hashes)
        sample = dataset[i]
        sid = row["sample_id"]
        prediction_path = relative_file(args.predictions_index.parent, index[sid])
        prediction_hashes[sid] = sha256(prediction_path)
        probability = original_probability(np.load(prediction_path, allow_pickle=False), sample["original_hw"],
                                           sample["resized_hw"], sample["padding_ltrb"], dataset.size)
        _, masks = read_sample(dataset.root, row)
        target = np.asarray(masks["target"], dtype=bool)
        valid = np.asarray(masks["valid"], dtype=bool)
        counts = binary_counts(probability, target, valid, args.threshold)
        prediction = probability >= args.threshold
        support = {g: np.asarray(masks[g], dtype=bool) & valid for g in NEGATIVE_GROUPS}
        frame = {"counts": counts, "negatives": {g: (int(prediction[m].sum()), int(m.sum()))
                                                 for g, m in support.items()},
                 "bio_robot_overlap": int((support["bio"] & support["robot"]).sum())}
        for level, key in (("totale", "tutte"), ("telecamera", row["camera"]), ("gruppo", row["group_id"])):
            buckets[level, row["site"], key].append(frame)
        rows, empty = instance_rows(debris[int(row["source_image_id"])], prediction, target, valid,
                                    frozen["cutoffs_relative"])
        excluded["instances_empty_after_rasterization"] += empty
        for band, eligible, correct in rows:
            sizes[band].append((eligible, correct))
        present = {band for band, _, _ in rows}
        if not any(eligible for _, eligible, _ in rows):
            excluded["images_without_eligible_instances"] += 1
        elif len(present) == 1:
            homogeneous[present.pop()].append(counts)
        else:
            excluded["images_multiple_bands"] += 1
    domains = sum_domains(args.method, args.threshold, "val", buckets)
    instances = sum_sizes(args.method, args.threshold, "val", sizes, homogeneous)
    return domains, instances, excluded, prediction_hashes


def save_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(args):
    if args.output.exists() or not args.output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una destinazione nuova in outputs/.")
    config, datasets, images, debris, hashes, label = development(args.data_root)
    calibrated = calibration(config, datasets["train"], images, debris, hashes, label)
    if args.command == "calibrate":
        args.output.parent.mkdir(parents=True, exist_ok=True)
        save_json(args.output, calibrated)
        return
    frozen = load_json(args.bands)
    if frozen != calibrated:
        raise ValueError("Le fasce non coincidono con la calibrazione congelata su Bistrina.")
    domains, sizes, excluded, predictions = evaluate(args, datasets["val"], debris, hashes, frozen)
    args.output.mkdir(parents=True)
    save_table(args.output / "domini.csv", domains)
    save_table(args.output / "dimensioni.csv", sizes)
    save_json(args.output / "rapporto.json",
              {"status": "PASSED", "method": args.method, "site": "Slano", "threshold": args.threshold,
               "images": len(datasets["val"]), "bands": frozen,
               "mask_policy": config["validity_policy"], "bands_sha256": sha256(args.bands),
               "script_sha256": sha256(Path(__file__)),
               "prediction_index_sha256": sha256(args.predictions_index),
               "prediction_sha256_by_id": predictions, "exclusions": dict(excluded),
               "domains": domains, "sizes": sizes, "optimizer_updates": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    modes = parser.add_subparsers(dest="command", required=True)
    fit = modes.add_parser("calibrate")
    fit.add_argument("--output", type=Path, required=True)
    score = modes.add_parser("evaluate")
    score.add_argument("--method", choices=("A_RAW", "B_ENHANCED"), required=True)
    score.add_argument("--threshold", type=float, required=True)
    score.add_argument("--predictions-index", type=Path, required=True)
    score.add_argument("--bands", type=Path, default=ROOT / "configs/p12_size_bands.json")
    score.add_argument("--output", type=Path, required=True)
    run(parser.parse_args())
