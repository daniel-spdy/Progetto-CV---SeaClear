"""Confronta cinque metodi con predizioni consegnate, senza target annotati.

CPU Windows e versioni uguali richiedono identita dei byte. Altri runtime
usano una tolleranza assoluta esplicita, registrando ogni differenza di maschera.
Un cambio di classe e ammesso solo nella banda numerica intorno alla soglia.
"""

import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
from PIL import Image
from seaclear.evaluate import original_probability
from seaclear.inference import load, sha256


def compare(output, references, manifest, config, mode="auto"):
    output, references = Path(output), Path(references)
    cfg, ref, report = load(config), load(references / "reference.json"), load(output / "report.json")
    with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
        ids = [r["sample_id"] for r in rows]
        by_id = {r["sample_id"]: r for r in rows}
    same = report["device"] == "cpu" and report["platform"].startswith("Windows") and all(
        report["versions"].get(p) == v for p, v in ref["versions"].items() if p in report["versions"])
    actual_mode = "exact" if mode == "exact" or mode == "auto" and same else "numerical"
    atol = 0 if actual_mode == "exact" else cfg["probability_atol"]
    results = []
    for method in ref["methods"]:
        with (output / method / "index.csv").open(encoding="utf-8", newline="") as stream:
            index = list(csv.DictReader(stream))
        if [r["sample_id"] for r in index] != ids:
            raise ValueError("ID o ordine delle predizioni non confrontabili.")
        for row in index:
            sid = row["sample_id"]
            expected = ref["files"][method + "/" + sid]
            reference = references / method / (sid + ".npy")
            current = output / method / row["probability_path"]
            if sha256(reference) != expected["probability_sha256"]:
                raise ValueError("Riferimento modificato: " + sid)
            a, b = np.load(reference, allow_pickle=False), np.load(current, allow_pickle=False)
            if a.shape != b.shape or b.dtype != np.float32 or not np.isfinite(b).all():
                raise ValueError("Probabilita non confrontabili.")
            delta = float(np.max(np.abs(a - b)))
            if delta > atol:
                raise ValueError(f"Differenza numerica oltre {atol}: {method}/{sid}, {delta}")
            mask_path = output / method / "masks" / (sid + ".png")
            with Image.open(mask_path) as stored:
                mask = np.asarray(stored)
                if stored.mode != "L" or not np.isin(mask, (0, 1)).all():
                    raise ValueError("La maschera deve essere PNG L con valori 0/1.")
            with Image.open(Path(manifest).parent / by_id[sid]["path"]) as rgb:
                width, height = rgb.size
            if mask.shape != (height, width):
                raise ValueError("Geometria della maschera diversa dall'RGB originale.")
            scale = cfg["size"] / max(width, height)
            rh, rw = max(1, round(height * scale)), max(1, round(width * scale))
            left, top = (cfg["size"] - rw) // 2, (cfg["size"] - rh) // 2
            restored = original_probability(a, [height, width], [rh, rw], [left, top, cfg["size"] - rw - left, cfg["size"] - rh - top], cfg["size"])
            actual = original_probability(b, [height, width], [rh, rw], [left, top, cfg["size"] - rw - left, cfg["size"] - rh - top], cfg["size"])
            if not np.array_equal(mask, (actual >= expected["threshold"]).astype(np.uint8)):
                raise ValueError("Maschera non coerente con la probabilita esportata.")
            changed = mask.astype(bool) != (restored >= expected["threshold"])
            if changed.any() and (actual_mode == "exact" or np.any(np.abs(restored[changed] - expected["threshold"]) > atol + 1e-6)):
                raise ValueError("Maschere diverse oltre la banda numerica della soglia.")
            npy_equal = sha256(current) == expected["probability_sha256"]
            png_equal = sha256(mask_path) == expected["mask_sha256"]
            if actual_mode == "exact" and not (npy_equal and png_equal):
                raise ValueError("Il confronto esatto richiede NPY e PNG identici.")
            results.append({"method": method, "sample_id": sid, "max_abs_probability_difference": delta,
                            "identical_npy": npy_equal, "identical_png": png_equal, "changed_mask_pixels": int(changed.sum())})
    result = {"status": "PASSED", "mode": actual_mode, "probability_atol": atol, "methods": ref["methods"],
              "images": len(ids), "comparisons": results, "optimizer_updates": 0,
              "scope": "Confronto con predizioni, nessuna metrica da target annotati."}
    (output / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--references", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--mode", choices=("auto", "exact", "numerical"), default="auto")
    args = parser.parse_args()
    result = compare(args.output, args.references, args.manifest, args.config, args.mode)
    print(json.dumps({k: result[k] for k in ("status", "mode", "images", "methods")}, indent=2))
