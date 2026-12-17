"""Ricalcola metriche e domini delle cinque uscite del replay completo Slano.

Riusa le funzioni di Emilio senza modificarle. Le fasce sono ricontrollate
una volta sui soli Bistrina. Il confronto esclude i percorsi di provenienza
dai confronti delle metriche, ma conserva conteggi, ID, supporti e soglie.
"""

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

from evaluate_day6_domains import ROOT, calibration, development, evaluate, save_json, save_table
from evaluate_pilot import run as pixels


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, default=Path("outputs/sviluppo-ricevuto"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    workspace, data_root, output = ROOT / args.workspace, ROOT / args.data_root, (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una destinazione nuova dentro outputs/.")
    comparison = load(workspace / "predictions/comparison.json")
    protocol = load(workspace / "bundle/final_protocol.json")
    inference = load(workspace / "predictions/report.json")
    if comparison["status"] != "PASSED" or comparison["images"] != 50 or inference["device"] != "cpu":
        raise ValueError("Serve il replay CPU completo verificato.")
    config, datasets, images, debris, hashes, label = development(data_root)
    calibrated = calibration(config, datasets["train"], images, debris, hashes, label)
    if calibrated != protocol["scoring"]["size_bands"]:
        raise ValueError("Fasce diverse dal protocollo approvato.")
    output.mkdir(parents=True)
    checks = {}
    for method, spec in protocol["operative_methods"].items():
        index = workspace / "predictions" / method / "index.csv"
        threshold = spec["threshold"]
        pixels(SimpleNamespace(root=data_root, predictions_index=index, output=output / method,
                               size=256, threshold=threshold))
        observed = load(output / method / "metriche.json")
        archive = ROOT / protocol["checkpoints"][spec["checkpoint"]]["archive"]
        with zipfile.ZipFile(archive) as z:
            name = f"evaluation/{method}/metriche.json" if method.startswith("C_") else "evaluation/metriche.json"
            expected = json.loads(z.read(name))
        for field in ("threshold", "size", "manifest_sha256", "global", "negative_groups", "per_image"):
            if observed[field] != expected[field]:
                raise ValueError("Metriche diverse dalla consegna: " + method + "/" + field)
        evaluation_args = SimpleNamespace(method=method, threshold=threshold, predictions_index=index)
        domains, sizes, excluded, predictions = evaluate(evaluation_args, datasets["val"], debris, hashes, calibrated)
        domain_dir = output / (method + "-domini")
        domain_dir.mkdir()
        save_table(domain_dir / "domini.csv", domains)
        save_table(domain_dir / "dimensioni.csv", sizes)
        save_json(domain_dir / "rapporto.json", {"method": method, "domains": domains, "sizes": sizes,
                  "exclusions": dict(excluded), "prediction_sha256_by_id": predictions})
        # Le tabelle C e B sono già nella consegna originale; A resta nei conteggi.
        prefix = f"evaluation/{method}-domini/" if method.startswith("C_") else "analisi-domini/"
        with zipfile.ZipFile(archive) as z:
            if prefix + "domini.csv" in z.namelist():
                for filename in ("domini.csv", "dimensioni.csv"):
                    if (domain_dir / filename).read_bytes() != z.read(prefix + filename):
                        raise ValueError("Tabella diversa dalla consegna: " + method + "/" + filename)
        checks[method] = {"threshold": threshold, "metrics_match_original_delivery": True,
                          "global": observed["global"], "negative_groups": observed["negative_groups"],
                          "per_image": len(observed["per_image"]), "domains": domains, "sizes": sizes}
        print("Metriche e domini verificati: " + method, flush=True)
    result = {"status": "PASSED", "images": 50, "methods": checks,
              "size_bands_reproduced_on_Bistrina": True,
              "manifest_sha256": hashlib.sha256((data_root / "manifest.csv").read_bytes()).hexdigest(),
              "optimizer_updates": 0, "network_training_budget_consumed": 0, "lokrum_images_used": 0}
    save_json(output / "report.json", result)


if __name__ == "__main__":
    main()
