"""Verifica uno ZIP Colab Slano completo e quantifica gli scarti numerici.

Non esegue codice contenuto nello ZIP. Ricalcola probabilita, maschere e
differenze sui pixel validi, mantenendo separati i risultati CPU ufficiali.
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
from seaclear.data import read_sample
from seaclear.evaluate import original_probability, scores


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, default=Path("outputs/sviluppo-ricevuto"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archive, data_root, output = ROOT / args.archive, ROOT / args.data_root, ROOT / args.output
    if output.exists():
        raise ValueError("Scegliere una nuova evidenza.")
    digest = sha256(archive.read_bytes())
    if digest != archive.with_suffix(".zip.sha256").read_text().split()[0]:
        raise ValueError("Archivio diverso dal suo SHA.")
    proposal = json.loads((ROOT / "Documenti/evidenze/emilio/giorno-10-congelamento-proposto.json").read_text())
    if sha256((data_root / "manifest.csv").read_bytes()) != proposal["data"]["transport_manifest_sha256"]:
        raise ValueError("Manifest di sviluppo non corrispondente al blocco.")
    if sha256((data_root / "receipt.json").read_bytes()) != proposal["data"]["development_receipt_sha256"]:
        raise ValueError("Ricevuta di sviluppo non corrispondente al blocco.")
    official = {r["method"]: r for r in proposal["validation"]["rows"] if r["method"] != "ALL_DEBRIS"}
    rows = {r["sample_id"]: r for r in csv.DictReader((data_root / "manifest.csv").open(encoding="utf-8-sig", newline="")) if r["split"] == "val"}
    data_receipt = json.loads((data_root / "receipt.json").read_text())
    deltas = {m: {k: 0 for k in ("tp", "fp", "fn", "tn", "bio_fp", "robot_fp")} for m in official}
    checks, labels_cache = [], {}
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if z.testzip() is not None or len(names) != len(set(names)):
            raise ValueError("CRC o nomi ZIP non validi.")
        if any(PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts or "\\" in n or ":" in n for n in names):
            raise ValueError("Percorsi ZIP non portabili.")
        receipt = json.loads(z.read("persistence.json"))
        if set(names) != set(receipt) | {"persistence.json"} or any(sha256(z.read(n)) != h for n, h in receipt.items()):
            raise ValueError("Ricevuta incompleta o file alterati.")
        protocol_bytes = z.read("bundle/final_protocol.json")
        if protocol_bytes.replace(b"\r\n", b"\n") != (ROOT / "configs/final_protocol.json").read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError("Protocollo diverso da quello approvato.")
        protocol = json.loads(protocol_bytes)
        registration = json.loads(z.read("bundle/freeze_registration.json"))
        if sha256(protocol_bytes.replace(b"\r\n", b"\n")) != registration["protocol_sha256_LF"]:
            raise ValueError("Registrazione del blocco non coerente.")
        session = json.loads(z.read("session.json"))
        report = json.loads(z.read("predictions/report.json"))
        comparison = json.loads(z.read("predictions/comparison.json"))
        if session["status"] != "PASSED" or session["device"] != "cpu" or session["images"] != 50 or session["optimizer_updates"] != 0:
            raise ValueError("Non e la prova CPU Slano completa.")
        cfg = json.loads(z.read("bundle/config.json"))
        if cfg != json.loads((ROOT / "configs/inference_development.json").read_text()):
            raise ValueError("Configurazione di inferenza diversa da quella verificata.")
        if report["status"] != "PASSED" or report["device"] != "cpu" or comparison["status"] != "PASSED" or len(comparison["comparisons"]) != 250:
            raise ValueError("Rapporti di inferenza e confronto non completi.")
        references = json.loads(z.read("references/reference.json"))
        inputs = list(csv.DictReader(io.StringIO(z.read("inputs/manifest.csv").decode("utf-8-sig"), newline="")))
        if len(inputs) != 50 or {r["sample_id"] for r in inputs} != set(rows):
            raise ValueError("Campioni non corrispondenti ai cinquanta Slano.")
        for tag, spec in protocol["checkpoints"].items():
            if sha256(z.read("bundle/" + tag + ".pt")) != spec["checkpoint_best_sha256"]:
                raise ValueError("Checkpoint diverso: " + tag)
        for method in official:
            index = list(csv.DictReader(io.StringIO(z.read(f"predictions/{method}/index.csv").decode())))
            if [r["sample_id"] for r in index] != [r["sample_id"] for r in inputs]:
                raise ValueError("ID o ordine modificati.")
            for source, prediction in zip(inputs, index):
                sid = source["sample_id"]
                expected = references["files"][method + "/" + sid]
                reference_bytes = z.read(f"references/{method}/{sid}.npy")
                if sha256(reference_bytes) != expected["probability_sha256"]:
                    raise ValueError("Riferimento modificato.")
                a = np.load(io.BytesIO(reference_bytes), allow_pickle=False)
                b = np.load(io.BytesIO(z.read(f"predictions/{method}/" + prediction["probability_path"])), allow_pickle=False)
                if a.shape != b.shape or b.shape != (256, 256) or b.dtype != np.float32 or not np.isfinite(b).all():
                    raise ValueError("Formato probabilita non valido.")
                difference = float(np.max(np.abs(a - b)))
                if difference > cfg["probability_atol"]:
                    raise ValueError("Differenza oltre la tolleranza.")
                rgb = z.read("inputs/" + source["path"])
                if sha256(rgb) != source["sha256"]:
                    raise ValueError("RGB alterato.")
                with Image.open(io.BytesIO(rgb)) as image:
                    width, height = image.size
                rh, rw = round(height * 256 / max(width, height)), round(width * 256 / max(width, height))
                left, top = (256 - rw) // 2, (256 - rh) // 2
                geometry = ([height, width], [rh, rw], [left, top, 256-rw-left, 256-rh-top], 256)
                pa, pb = original_probability(a, *geometry), original_probability(b, *geometry)
                with Image.open(io.BytesIO(z.read(f"predictions/{method}/masks/{sid}.png"))) as image:
                    mask = np.array(image)
                    if image.mode != "L":
                        raise ValueError("Modo PNG non valido.")
                threshold = protocol["operative_methods"][method]["threshold"]
                if not np.array_equal(mask, (pb >= threshold).astype(np.uint8)):
                    raise ValueError("Maschera incoerente con probabilita e soglia.")
                old = pa >= threshold
                changed = mask.astype(bool) != old
                if np.any(np.abs(pa[changed] - threshold) > cfg["probability_atol"] + 1e-6):
                    raise ValueError("Cambio di classe fuori dalla banda numerica.")
                item = {"method": method, "sample_id": sid, "max_abs_probability_difference": difference,
                        "changed_pixels": int(changed.sum()), "changed_valid_pixels": 0}
                if changed.any():
                    if sid not in labels_cache:
                        row = rows[sid]
                        for field in ("mask_path", "valid_path", "bio_path", "robot_path", "conflict_path"):
                            if sha256((data_root / row[field]).read_bytes()) != data_receipt[row[field]]:
                                raise ValueError("Maschere di valutazione alterate.")
                        _, labels_cache[sid] = read_sample(data_root, row)
                    labels = labels_cache[sid]
                    valid = np.asarray(labels["valid"], bool)
                    target = np.asarray(labels["target"], bool)
                    relevant = changed & valid
                    item["changed_valid_pixels"] = int(relevant.sum())
                    item["changed_coordinates_yx"] = np.argwhere(changed).tolist()
                    for pred, sign in ((old, -1), (mask.astype(bool), 1)):
                        for key, selected in (("tp", pred & target), ("fp", pred & ~target), ("fn", ~pred & target), ("tn", ~pred & ~target)):
                            deltas[method][key] += sign * int((selected & relevant).sum())
                        for group in ("bio", "robot"):
                            deltas[method][group + "_fp"] += sign * int((pred & np.asarray(labels[group], bool) & relevant).sum())
                archived = next(c for c in comparison["comparisons"] if c["method"] == method and c["sample_id"] == sid)
                if difference != archived["max_abs_probability_difference"] or item["changed_pixels"] != archived["changed_mask_pixels"]:
                    raise ValueError("Rapporto del confronto non riprodotto.")
                checks.append(item)
        for row in inputs:
            sid = row["sample_id"]
            values = [np.load(io.BytesIO(z.read(f"predictions/{m}/probabilities/{sid}.npy")), allow_pickle=False) for m in ("C_RAW", "C_ENHANCED", "C_MEAN")]
            if not np.array_equal(values[2], (values[0] + values[1]) * np.float32(.5)):
                raise ValueError("Media C non esatta.")
        effects = {}
        for method, delta in deltas.items():
            counts = {k: official[method][k] + delta[k] for k in ("tp", "fp", "fn", "tn")}
            effects[method] = {"count_deltas_vs_official": delta, "colab_scores": scores(counts)}
        result = {"status": "PASSED", "archive": args.archive.as_posix(), "archive_sha256": digest,
                  "archive_bytes": archive.stat().st_size, "receipt_files_verified": len(receipt),
                  "session": session, "versions": report["versions"], "delivery_commit": registration["delivery_commit"],
                  "seconds_per_model": {m: v["seconds"] for m, v in report["models"].items()},
                  "independent_comparisons": len(checks), "comparisons": checks,
                  "max_abs_probability_difference": max(c["max_abs_probability_difference"] for c in checks),
                  "changed_pixels": sum(c["changed_pixels"] for c in checks),
                  "changed_valid_pixels": sum(c["changed_valid_pixels"] for c in checks),
                  "metric_effects": effects, "c_mean_exact": True, "official_results_overwritten": False,
                  "optimizer_updates": 0, "network_training_budget_consumed": 0, "lokrum_images_used": 0}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("status", "receipt_files_verified", "independent_comparisons", "changed_pixels", "changed_valid_pixels", "metric_effects")}, indent=2))


if __name__ == "__main__":
    main()
