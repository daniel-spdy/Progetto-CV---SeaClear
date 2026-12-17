"""Verifica il replay Colab della campagna finale senza leggere ground truth.

Confronta tutti i file con la ricevuta e tutte le predizioni con il primo
export CPU. I pixel cambiati restano scarti numerici da consegnare a Emilio,
non vengono classificati come errori o successi senza i riferimenti di test.
"""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
from PIL import Image
from seaclear.evaluate import original_probability


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--official-predictions", type=Path, default=Path("outputs/p12-cpu-v1-final-v1-lokrum-inferenza/predictions"))
    args = parser.parse_args()
    archive, output = ROOT / args.archive, ROOT / args.output
    if output.exists():
        raise ValueError("Scegliere una nuova evidenza.")
    digest = sha256(archive.read_bytes())
    if digest != archive.with_suffix(".zip.sha256").read_text().split()[0]:
        raise ValueError("ZIP diverso dal suo SHA.")
    official = ROOT / args.official_predictions
    official_report = json.loads((official / "report.json").read_text())
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if z.testzip() is not None or len(names) != len(set(names)):
            raise ValueError("CRC o nomi ZIP non validi.")
        if any(PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts or "\\" in n or ":" in n for n in names):
            raise ValueError("Percorsi ZIP non portabili.")
        receipt = json.loads(z.read("persistence.json"))
        if set(names) != set(receipt) | {"persistence.json"} or any(sha256(z.read(n)) != h for n, h in receipt.items()):
            raise ValueError("File diversi dalla ricevuta.")
        protocol_bytes = z.read("bundle/final_protocol.json")
        if protocol_bytes.replace(b"\r\n", b"\n") != (ROOT / "configs/final_protocol.json").read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError("Protocollo diverso da quello congelato.")
        protocol = json.loads(protocol_bytes)
        session = json.loads(z.read("session.json"))
        report = json.loads(z.read("predictions/report.json"))
        comparison = json.loads(z.read("predictions/comparison.json"))
        reference = json.loads(z.read("references/reference.json"))
        if session["status"] != "PASSED" or session["device"] != "cpu" or session["images"] != 100 or session["optimizer_updates"] != 0:
            raise ValueError("Serve il replay CPU completo dei cento Lokrum.")
        if report["scope"] != "frozen_final_test" or report["campaign_id"] != official_report["campaign_id"]:
            raise ValueError("Campagna o scope non corrispondenti.")
        if reference["source_report_sha256"] != sha256((official / "report.json").read_bytes()):
            raise ValueError("Riferimento diverso dalla prima inferenza ufficiale.")
        for tag, spec in protocol["checkpoints"].items():
            if sha256(z.read("bundle/" + tag + ".pt")) != spec["checkpoint_best_sha256"]:
                raise ValueError("Pesi diversi dal congelamento.")
        proof = json.loads(z.read("bundle/campaign_inputs.json"))
        if proof["runtime_source_sha256_LF"] != report["runtime_source_sha256_LF"]:
            raise ValueError("Sorgenti diversi dal collaudo.")
        for name, h in proof["runtime_source_sha256_LF"].items():
            if sha256(z.read("code/" + name).replace(b"\r\n", b"\n")) != h:
                raise ValueError("Sorgente alterato: " + name)
        rows = list(csv.DictReader(io.StringIO(z.read("inputs/manifest.csv").decode("utf-8-sig"), newline="")))
        if len(rows) != 100 or [r["sample_id"] for r in rows] != proof["sample_ids"] or any(r["site"] != "Lokrum" or r["split"] != "test" for r in rows):
            raise ValueError("Manifest diverso dai cento ID registrati.")
        cfg = json.loads(z.read("bundle/config.json"))
        summaries, changes = {}, []
        for method, spec in protocol["operative_methods"].items():
            maximum, changed_pixels, changed_images, identical_masks = 0., 0, 0, 0
            index = list(csv.DictReader(io.StringIO(z.read(f"predictions/{method}/index.csv").decode())))
            if [r["sample_id"] for r in index] != proof["sample_ids"]:
                raise ValueError("Indice non allineato al manifest.")
            for row, entry in zip(rows, index):
                sid = row["sample_id"]
                expected = reference["files"][method + "/" + sid]
                raw_reference = z.read(f"references/{method}/{sid}.npy")
                if sha256(raw_reference) != expected["probability_sha256"] or sha256((official / method / entry["probability_path"]).read_bytes()) != sha256(raw_reference):
                    raise ValueError("Probabilita di riferimento modificate.")
                a = np.load(io.BytesIO(raw_reference), allow_pickle=False)
                b = np.load(io.BytesIO(z.read(f"predictions/{method}/" + entry["probability_path"])), allow_pickle=False)
                if a.shape != b.shape or b.shape != (256, 256) or b.dtype != np.float32 or not np.isfinite(b).all() or b.min() < 0 or b.max() > 1:
                    raise ValueError("Formato probabilita non valido.")
                delta = float(np.max(np.abs(a-b)))
                if delta > cfg["probability_atol"]:
                    raise ValueError("Scarto numerico oltre la tolleranza.")
                rgb = z.read("inputs/" + row["path"])
                if sha256(rgb) != row["sha256"]:
                    raise ValueError("RGB alterato.")
                with Image.open(io.BytesIO(rgb)) as image:
                    w, h = image.size
                rh, rw = round(h*256/max(h,w)), round(w*256/max(h,w))
                left, top = (256-rw)//2, (256-rh)//2
                geometry = ([h,w], [rh,rw], [left,top,256-rw-left,256-rh-top], 256)
                pa, pb = original_probability(a,*geometry), original_probability(b,*geometry)
                with Image.open(io.BytesIO(z.read(f"predictions/{method}/masks/{sid}.png"))) as mask:
                    stored = np.array(mask)
                    if mask.mode != "L" or stored.shape != (h,w) or not np.array_equal(stored, (pb >= spec["threshold"]).astype(np.uint8)):
                        raise ValueError("Maschera o geometria non coerenti.")
                changed = stored.astype(bool) != (pa >= spec["threshold"])
                if np.any(np.abs(pa[changed] - spec["threshold"]) > cfg["probability_atol"] + 1e-6):
                    raise ValueError("Pixel modificato oltre la banda numerica.")
                archived = next(c for c in comparison["comparisons"] if c["method"] == method and c["sample_id"] == sid)
                count = int(changed.sum())
                if delta != archived["max_abs_probability_difference"] or count != archived["changed_mask_pixels"]:
                    raise ValueError("Rapporto del confronto non riprodotto.")
                if count:
                    changes.append({"method": method, "sample_id": sid, "pixels": count,
                                    "coordinates_yx": np.argwhere(changed).tolist()})
                maximum = max(maximum, delta)
                changed_pixels += count
                changed_images += bool(count)
                identical_masks += count == 0
            summaries[method] = {"comparisons": 100, "max_abs_probability_difference": maximum,
                                 "changed_mask_pixels": changed_pixels, "changed_images": changed_images,
                                 "identical_class_masks": identical_masks}
        for row in rows:
            sid = row["sample_id"]
            values = [np.load(io.BytesIO(z.read(f"predictions/{m}/probabilities/{sid}.npy")), allow_pickle=False) for m in ("C_RAW","C_ENHANCED","C_MEAN")]
            if not np.array_equal(values[2], (values[0]+values[1])*np.float32(.5)):
                raise ValueError("Media C non esatta.")
        result = {"status":"PASSED", "archive":args.archive.as_posix(), "archive_bytes":archive.stat().st_size,
                  "archive_sha256":digest, "receipt_files_verified":len(receipt), "session":session,
                  "versions":report["versions"], "seconds_per_model":{k:v["seconds"] for k,v in report["models"].items()},
                  "independent_comparisons":500, "summaries":summaries, "changed_pixels":changes,
                  "max_abs_probability_difference":max(s["max_abs_probability_difference"] for s in summaries.values()),
                  "changed_mask_pixels_total":sum(s["changed_mask_pixels"] for s in summaries.values()),
                  "all_changes_within_threshold_band":True, "C_mean_exact":True,
                  "ground_truth_read":False, "test_metric_effects_computed":False,
                  "official_reference_overwritten":False, "optimizer_updates":0,
                  "network_training_budget_consumed":0}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("status","receipt_files_verified","independent_comparisons","summaries","changed_mask_pixels_total")},indent=2))


if __name__ == "__main__":
    main()
