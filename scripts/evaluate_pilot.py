"""Valuta le predizioni di Slano sul manifest pilota o di sviluppo ricevuto."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from seaclear.data import PilotDataset, read_sample, relative_file
from seaclear.evaluate import binary_counts, original_probability, scores


def run(args):
    output = args.output.resolve()
    if output == args.root.resolve() or output.is_relative_to(args.root.resolve()):
        raise ValueError("Salvare i risultati fuori dal pacchetto pilota verificato.")
    if output.exists():
        raise FileExistsError("Scegliere una destinazione nuova per la valutazione.")
    dataset = PilotDataset(args.root / "manifest.csv", split="val", size=args.size)
    with args.predictions_index.open(encoding="utf-8-sig", newline="") as stream:
        index = list(csv.DictReader(stream))
    expected = {r["sample_id"] for r in dataset.rows}
    if len(index) != len(expected) or {r["sample_id"] for r in index} != expected:
        raise ValueError("L'indice deve contenere esattamente una predizione per ciascun ID Slano.")
    by_id = {r["sample_id"]: r for r in index}
    total = {k: 0 for k in ("tp", "fp", "fn", "tn")}
    negative = {group: {"fp": 0, "denominator": 0} for group in ("bio", "robot")}
    results = []
    output.mkdir(parents=True)
    for row, sample in zip(dataset.rows, dataset):
        sid = row["sample_id"]
        path = relative_file(args.predictions_index.resolve().parent, by_id[sid]["probability_path"])
        probability = original_probability(np.load(path, allow_pickle=False), sample["original_hw"],
                                           sample["resized_hw"], sample["padding_ltrb"], args.size)
        rgb, images = read_sample(dataset.root, row)
        masks = {k: np.asarray(v) for k, v in images.items()}
        counts = binary_counts(probability, masks["target"], masks["valid"], args.threshold)
        for key in total:
            total[key] += counts[key]
        for group in negative:
            support = masks[group].astype(bool) & masks["valid"].astype(bool)
            negative[group]["denominator"] += int(support.sum())
            negative[group]["fp"] += int(((probability >= args.threshold) & support).sum())
        results.append({"sample_id": sid, **scores(counts), "probability_sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        # La figura mantiene distinguibili aree escluse, riferimento e predizione completa.
        valid = masks["valid"].astype(bool)
        gt = np.full((*valid.shape, 3), 100, dtype=np.uint8)
        gt[valid & (masks["target"] == 0)] = (40, 180, 90)
        gt[valid & (masks["target"] == 1)] = (255, 110, 30)
        pred = np.zeros_like(gt)
        pred[probability >= args.threshold] = (255, 110, 30)
        panel = Image.new("RGB", (1800, 398), "white")
        for x, image in [(0, rgb), (600, Image.fromarray(gt)), (1200, Image.fromarray(pred))]:
            panel.paste(image.resize((600, 338), Image.Resampling.NEAREST), (x, 60))
        ImageDraw.Draw(panel).text((8, 8), f"{sid} | RGB / riferimento valido / predizione completa\n"
                                  "Metrica calcolata sui soli pixel validi annotati",
                                  fill="black", font=ImageFont.load_default(size=17))
        panel.save(output / f"{sid}.jpg", quality=92)
    for values in negative.values():
        values["fp_rate"] = values["fp"] / values["denominator"] if values["denominator"] else None
    # Il formato e i conteggi restano comuni; la descrizione segue il campione effettivo.
    report = {"scope": f"Slano, {len(dataset)} immagini, soli pixel annotati non ambigui",
              "threshold": args.threshold, "size": args.size,
              "manifest_sha256": hashlib.sha256((args.root / "manifest.csv").read_bytes()).hexdigest(),
              "prediction_index_sha256": hashlib.sha256(args.predictions_index.read_bytes()).hexdigest(),
              "global": scores(total), "negative_groups": negative, "per_image": results}
    (output / "metriche.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["global"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--predictions-index", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--size", type=int, default=256)
    run(parser.parse_args())
