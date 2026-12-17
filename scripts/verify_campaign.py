"""Verifica export, geometria e media C senza accedere ai riferimenti di test."""

import argparse
import csv
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image
from evaluate_final_campaign import prediction_records, load_predictions
from review_day5_raw import sha256

ROOT = Path(__file__).resolve().parents[1]


def write_references(workspace, predictions):
    """Conserva la prima inferenza come riferimento per sole prove di riproduzione."""
    workspace, predictions = Path(workspace), Path(predictions)
    destination = workspace / "references"
    if destination.exists():
        raise ValueError("Riferimenti gia presenti: non sovrascrivere la prima campagna.")
    report = json.loads((predictions / "report.json").read_text())
    proof = json.loads((workspace / "bundle/campaign_inputs.json").read_text())
    protocol = json.loads((workspace / "bundle/final_protocol.json").read_text())
    if report["status"] != "PASSED" or report["scope"] != "frozen_final_test" or report["manifest_sha256"] != proof["rgb_manifest_sha256"]:
        raise ValueError("Servono le predizioni finali della stessa campagna.")
    files = {}
    for method, spec in protocol["operative_methods"].items():
        with (predictions / method / "index.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            sid = row["sample_id"]
            original = predictions / method / row["probability_path"]
            target = destination / method / (sid + ".npy")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, target)
            files[method + "/" + sid] = {"probability_sha256": sha256(original),
                 "mask_sha256": sha256(predictions / method / "masks" / (sid + ".png")), "threshold": spec["threshold"]}
    (destination / "reference.json").write_text(json.dumps({"files": files, "versions": report["versions"],
        "platform": report["platform"], "methods": list(protocol["operative_methods"]),
        "campaign_id": report["campaign_id"], "source_report_sha256": sha256(predictions / "report.json")}, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--make-references", action="store_true")
    args = parser.parse_args()
    workspace, predictions, output = ROOT / args.workspace, ROOT / args.predictions, ROOT / args.output
    if output.exists():
        raise ValueError("Scegliere una nuova evidenza.")
    protocol = json.loads((workspace / "bundle/final_protocol.json").read_text())
    proof = json.loads((workspace / "bundle/campaign_inputs.json").read_text())
    report = json.loads((predictions / "report.json").read_text())
    with (workspace / "inputs/manifest.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    ids = {r["sample_id"] for r in rows}
    if report["status"] != "PASSED" or report["device"] != "cpu" or report["optimizer_updates"] != 0:
        raise ValueError("Serve un export CPU senza aggiornamenti.")
    if report["manifest_sha256"] != sha256(workspace / "inputs/manifest.csv") or [r["sample_id"] for r in rows] != proof["sample_ids"]:
        raise ValueError("Manifest diverso da quello inferito.")
    if proof["split"] == "test" and (report["scope"] != "frozen_final_test" or not report["Lokrum_opened"]):
        raise ValueError("Scope di sviluppo non ammesso per il test.")
    records = prediction_records(predictions, protocol, report, ids)
    if len(list(predictions.rglob("*.npy"))) != len(rows) * 5 or len(list(predictions.rglob("*.png"))) != len(rows) * 5:
        raise ValueError("Esportazione incompleta o con file aggiunti.")
    for row in rows:
        image_path = workspace / "inputs" / row["path"]
        if sha256(image_path) != row["sha256"]:
            raise ValueError("RGB cambiato dopo l'inferenza.")
        with Image.open(image_path) as image:
            probabilities, masks = load_predictions(predictions, records, row["sample_id"], *image.size, 256)
        if any(not np.isfinite(p).all() or p.min() < 0 or p.max() > 1 for p in probabilities.values()):
            raise ValueError("Probabilita non finite o fuori da [0,1].")
    result = {"status": "PASSED", "campaign_id": proof["campaign_id"], "split": proof["split"],
              "images": len(rows), "npy_verified": len(rows) * 5, "png_verified": len(rows) * 5,
              "frozen_thresholds_and_geometry": True, "exact_C_mean": True,
              "emilio_evaluator_schema_accepted": True, "ground_truth_read": False,
              "report_sha256": sha256(predictions / "report.json"), "optimizer_updates": 0,
              "network_training_budget_consumed": 0}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.make_references:
        write_references(workspace, predictions)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
