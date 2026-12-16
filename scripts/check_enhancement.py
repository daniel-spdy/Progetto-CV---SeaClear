"""Verifica la ricetta Enhanced su sviluppo, senza aggiornare una rete.

Salva statistiche per immagine e tavole RAW/WB/Enhanced per la revisione visiva.
Le soglie di attenzione segnalano casi da guardare: non scelgono la ricetta
in base alla IoU e non certificano la qualita della segmentazione.
"""

import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import cv2
import numpy as np
from PIL import Image, ImageDraw
import torch
from torch.utils.data import DataLoader

from seaclear.baseline import preflight, sha256
from seaclear.data import PilotDataset, relative_file
from seaclear.enhancement import EnhancedDataset, enhance_rgb, load_recipe, white_balance_rgb
from seaclear.model import MobileNetUNet
from seaclear.train import segmentation_loss, seed_everything


def synthetic_checks(recipe):
    """Include un WB calcolato a mano, canali nulli e clipping noto."""
    color = np.full((16, 16, 3), (60, 120, 180), dtype=np.uint8)
    balanced, info = white_balance_rgb(color, recipe)
    if not np.all(balanced == (75, 120, 144)) or not np.array_equal(info["gains_rgb"], (1.25, 1, .8)):
        raise ValueError("White Balance diverso dal caso calcolato a mano.")
    clipping = np.full((10, 10, 3), (0, 255, 255), dtype=np.uint8)
    clipping[0, 0] = (255, 0, 0)
    clipped, diagnostic = white_balance_rgb(clipping, recipe)
    if diagnostic["clipped_pixel_fraction"] != .01 or clipped[0, 0, 0] != 255:
        raise ValueError("Clipping diverso dal caso manuale: un pixel su cento.")
    cases = {"nero": np.zeros((16, 16, 3), np.uint8), "bianco": np.full((16, 16, 3), 255, np.uint8),
             "grigio": np.full((16, 16, 3), 90, np.uint8), "canali_nulli": clipping,
             "pixel_singolo": np.zeros((1, 1, 3), np.uint8),
             "non_divisibile_per_griglia": np.random.default_rng(42).integers(0, 256, (19, 31, 3), dtype=np.uint8)}
    for name, image in cases.items():
        original = image.copy()
        result, diagnostics = enhance_rgb(image, recipe)
        repeated, _ = enhance_rgb(image, recipe)
        if (result.shape != image.shape or result.dtype != np.uint8 or not np.array_equal(image, original)
                or not np.array_equal(result, repeated) or not diagnostics["lab_chroma_unchanged_before_rgb_conversion"]):
            raise ValueError("Correzione non ripetibile, input modificato o geometria errata: " + name)
    for invalid in (np.zeros((2, 2, 3), np.float32), np.zeros((2, 2), np.uint8), np.zeros((2, 2, 4), np.uint8)):
        try:
            enhance_rgb(invalid, recipe)
        except ValueError:
            continue
        raise ValueError("Input ambiguo accettato dalla correzione.")
    return {"manual_wb_rgb": [75, 120, 144], "manual_clipped_pixel_fraction": .01,
            "edge_cases": list(cases), "input_unchanged": True, "deterministic": True,
            "invalid_inputs_rejected": True, "lab_chroma_unchanged_before_rgb_conversion": True}


def endpoints(rgb):
    """Quota di canali a 0 o 255, distinta dai valori tagliati prima del WB."""
    return float(((rgb == 0) | (rgb == 255)).mean())


def make_boards(output, datasets, records, recipe):
    """Sceglie buio, mediana e chiaro per ciascuna coppia sito/telecamera."""
    groups = defaultdict(list)
    rows = {r["sample_id"]: (ds.root, r) for ds in datasets.values() for r in ds.rows}
    for record in records:
        groups[record["site"], record["camera"]].append(record)
    selected = []
    for number, (group, items) in enumerate(sorted(groups.items()), 1):
        ordered = sorted(items, key=lambda r: (r["raw_mean"], r["sample_id"]))
        chosen = [ordered[0], ordered[len(ordered) // 2], ordered[-1]]
        board = Image.new("RGB", (1152, 3 * 254), "white")
        draw = ImageDraw.Draw(board)
        for line, record in enumerate(chosen):
            root, row = rows[record["sample_id"]]
            with Image.open(relative_file(root, row["path"])) as image:
                raw = np.array(image)
            wb, _ = white_balance_rgb(raw, recipe)
            enhanced, _ = enhance_rgb(raw, recipe)
            for column, (label, array) in enumerate((("RAW", raw), ("WB", wb), ("Enhanced", enhanced))):
                x, y = column * 384, line * 254
                draw.text((x + 5, y + 3), f"{record['sample_id']} | {label}", fill="black")
                board.paste(Image.fromarray(array).resize((384, 216), Image.Resampling.BILINEAR), (x, y + 23))
            draw.text((5, line * 254 + 239), " | ".join(group), fill="black")
        filename = f"tavola-{number:02d}.jpg"
        board.save(output / filename, quality=92)
        selected.append({"path": filename, "site": group[0], "camera": group[1],
                         "sample_ids_dark_median_bright": [r["sample_id"] for r in chosen]})
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("outputs/sviluppo-ricevuto"))
    parser.add_argument("--recipe", type=Path, default=Path("configs/enhancement_wb_clahe.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    recipe_path = ROOT / args.recipe
    recipe = load_recipe(recipe_path)
    config = json.loads((ROOT / "configs/baseline_ab_cpu.json").read_text(encoding="utf-8"))
    root = (ROOT / args.data_root).resolve()
    checked = preflight(root, config, ROOT)
    synthetic = synthetic_checks(recipe)
    output.mkdir(parents=True)
    raw_sets = {s: PilotDataset(root / "manifest.csv", split=s, size=config["size"],
                               mean=config["mean"], std=config["std"]) for s in ("train", "val")}
    enhanced_sets = {s: EnhancedDataset(ds, recipe) for s, ds in raw_sets.items()}
    records = []
    begin = perf_counter()
    for split, dataset in raw_sets.items():
        for i, row in enumerate(dataset.rows):
            sample = dataset[i]
            with Image.open(relative_file(root, row["path"])) as image:
                rgb = np.array(image)
            before = rgb.copy()
            tick = perf_counter()
            enhanced, diagnostics = enhance_rgb(rgb, recipe)
            seconds = perf_counter() - tick
            if not np.array_equal(rgb, before) or enhanced.shape != rgb.shape:
                raise ValueError("Originale modificato o geometria errata.")
            actual = enhanced_sets[split][i]
            for key, value in sample.items():
                if key != "image" and not np.array_equal(value, actual[key]):
                    raise ValueError("Campo condiviso modificato dalla vista Enhanced: " + key)
            # Ricostruzione indipendente del letterbox per verificare contenuto e padding.
            rh, rw = map(int, sample["resized_hw"])
            left, top, _, _ = map(int, sample["padding_ltrb"])
            canvas = Image.new("RGB", (dataset.size, dataset.size), 0)
            canvas.paste(Image.fromarray(enhanced).resize((rw, rh), Image.Resampling.BILINEAR), (left, top))
            expected = (np.asarray(canvas).astype(np.float32) / 255 - dataset.mean) / dataset.std
            if not np.array_equal(actual["image"], expected.transpose(2, 0, 1)):
                raise ValueError("Ordine della correzione, resize o padding non coerenti.")
            record = {"sample_id": row["sample_id"], "site": row["site"], "camera": row["camera"], "split": split,
                      "raw_mean": float(rgb.mean()), "enhanced_mean": float(enhanced.mean()),
                      "raw_endpoint_channel_fraction": endpoints(rgb),
                      "enhanced_endpoint_channel_fraction": endpoints(enhanced),
                      "wb_clipped_pixel_fraction": diagnostics["clipped_pixel_fraction"],
                      "gain_r": diagnostics["gains_rgb"][0], "gain_g": diagnostics["gains_rgb"][1],
                      "gain_b": diagnostics["gains_rgb"][2], "correction_seconds": seconds}
            record["endpoint_channel_fraction_delta"] = record["enhanced_endpoint_channel_fraction"] - record["raw_endpoint_channel_fraction"]
            records.append(record)
            if len(records) % 25 == 0:
                print(f"Verificati {len(records)}/250 frame: RGB, maschere, metadati e padding.", flush=True)
    audit_seconds = perf_counter() - begin
    with (output / "statistiche-per-immagine.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    boards = make_boards(output, raw_sets, records, recipe)
    seed_everything(config["seed"], config["torch_threads"])
    model = MobileNetUNet(weights=None, freeze_encoder=True)
    initial = torch.load(ROOT / config["initialization_checkpoint"], map_location="cpu", weights_only=True)
    model.load_state_dict(initial["model_state"])
    model.eval()
    batch = next(iter(DataLoader(enhanced_sets["train"], batch_size=config["batch_size"], shuffle=False)))
    with torch.no_grad():
        logits = model(batch["image"])
        loss = segmentation_loss(logits, batch["target"], batch["valid"], dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
    if list(logits.shape) != [2, 2, 256, 256] or not torch.isfinite(logits).all():
        raise ValueError("Output del modello non valido.")
    if not all(torch.equal(v, initial["model_state"][k]) for k, v in model.state_dict().items()):
        raise ValueError("La prova ha modificato pesi o buffer.")
    # Il caso che supera la soglia di attenzione richiede revisione, non un tuning automatico.
    flagged = [r for r in records if r["wb_clipped_pixel_fraction"] > .01 or r["endpoint_channel_fraction_delta"] > .01]
    result = {"status": "AUTOMATED_CHECKS_PASSED_VISUAL_REVIEW_PENDING",
              "timestamp_utc": datetime.now(timezone.utc).isoformat(), "responsible": "Daniel Spedicato",
              "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "recipe": recipe, "recipe_sha256": sha256(recipe_path), "preflight": checked,
              "versions": {p: version(p) for p in ("numpy", "Pillow", "opencv-python-headless", "torch", "torchvision", "pycocotools")},
              "python": platform.python_version(), "device": "cpu", "opencv_threads": cv2.getNumThreads(),
              "opencl_used": cv2.ocl.useOpenCL(), "synthetic_checks": synthetic,
              "images_verified": len(records), "counts": {s: len(ds) for s, ds in raw_sets.items()},
              "checks": {"all_non_image_fields_identical_to_raw": True, "all_original_shapes_preserved": True,
                         "letterbox_and_normalization_verified": True, "inputs_unchanged": True},
              "model_check": {"batch_ids": batch["sample_id"], "logits_shape": list(logits.shape),
                              "loss": {k: float(v) for k, v in loss.items()}, "weights_and_buffers_unchanged": True,
                              "initialization_sha256": sha256(ROOT / config["initialization_checkpoint"])},
              "statistics": {"mean_correction_seconds": float(np.mean([r["correction_seconds"] for r in records])),
                             "audit_seconds": audit_seconds,
                             "max_wb_clipped_pixel_fraction": max(r["wb_clipped_pixel_fraction"] for r in records),
                             "max_endpoint_channel_fraction_delta": max(r["endpoint_channel_fraction_delta"] for r in records),
                             "attention_threshold_each_fraction": .01, "flagged_count": len(flagged),
                             "flagged_ids": [r["sample_id"] for r in flagged],
                             "top_3_wb_clipping": sorted(records, key=lambda r: -r["wb_clipped_pixel_fraction"])[:3],
                             "top_3_endpoint_delta": sorted(records, key=lambda r: -r["endpoint_channel_fraction_delta"])[:3]},
              "boards": boards, "optimizer_updates": 0, "network_training_budget_consumed": 0,
              "limits": ["Costo della sola correzione RGB, esclusi I/O e modello; audit_seconds include verifiche duplicate.",
                         "Saturazione finale RGB osservata, senza separare clipping di gamut e arrotondamento Lab.",
                         "Nessuna prova che la correzione migliori la segmentazione prima del confronto A/B."]}
    sources = list((ROOT / "src/seaclear").glob("*.py")) + [Path(__file__).resolve(), recipe_path,
               ROOT / "configs/baseline_ab_cpu.json", ROOT / "requirements-enhancement.txt"]
    result["source_sha256"] = {}
    for source in sources:
        relative = source.relative_to(ROOT)
        destination = output / "code" / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        result["source_sha256"][relative.as_posix()] = sha256(source)
    (output / "report.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("status", "images_verified", "model_check", "statistics", "boards")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
