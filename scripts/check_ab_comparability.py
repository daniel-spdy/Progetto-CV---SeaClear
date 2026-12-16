"""Verifica parita A/B e riassume i risultati di sviluppo senza riaddestrare.

Le analisi degli errori restano nel valutatore di Emilio. Qui si controllano
contratti, configurazioni, aggiornamenti e ordine dei dati effettivamente usati.
"""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from seaclear.baseline import sha256


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a-run", type=Path, default=Path("outputs/A-raw-p12-cpu-v1-seed42"))
    parser.add_argument("--b-run", type=Path, default=Path("outputs/B-enhanced-p12-cpu-v1-seed42"))
    parser.add_argument("--output", type=Path, default=Path("outputs/confronto-A-B-slano"))
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    roots = [ROOT / args.a_run, ROOT / args.b_run]
    reports = [load(p / "report.json") for p in roots]
    evidence = [load(ROOT / ("Documenti/evidenze/daniel/" + name)) for name in
                ("giorno-05-A-finale.json", "giorno-07-B-finale.json")]
    if [r["method"] for r in reports] != ["A_RAW", "B_ENHANCED"]:
        raise ValueError("Ordine dei metodi errato.")
    if any(r["status"] != "PASSED" or r["training"]["completed_epochs"] != 20
           or r["training"]["updates"] != 2000 or e["status"] != "PASSED"
           for r, e in zip(reports, evidence)):
        raise ValueError("Le due baseline non sono complete e verificate.")
    common = {k: v for k, v in reports[1]["config"].items()
              if k not in {"enhancement_recipe", "enhancement_recipe_reference_sha256"}}
    common["method"] = "A_RAW"
    if common != reports[0]["config"]:
        raise ValueError("Parametri comuni differenti tra A e B.")
    for name, digest in reports[0]["source_sha256"].items():
        if name.startswith("src/") and reports[1]["source_sha256"].get(name) != digest:
            raise ValueError("Sorgenti scientifici comuni differenti: " + name)
    histories = [load(p / "epochs.json") for p in roots]
    for a, b in zip(*histories):
        if a["epoch"] != b["epoch"]:
            raise ValueError("Epoche non corrispondenti.")
        if [(x["sample_ids"], x.get("update")) for x in a["batches"]] != [(x["sample_ids"], x.get("update")) for x in b["batches"]]:
            raise ValueError("Ordine di campionamento o aggiornamenti differenti.")
    metrics = [e["metrics"] for e in evidence]
    by_id = [{r["sample_id"]: r for r in m["per_image"]} for m in metrics]
    if set(by_id[0]) != set(by_id[1]) or len(by_id[0]) != 50:
        raise ValueError("ID delle predizioni non confrontabili.")
    for sid, a in by_id[0].items():
        b = by_id[1][sid]
        if a["tp"] + a["fn"] != b["tp"] + b["fn"] or a["fp"] + a["tn"] != b["fp"] + b["tn"]:
            raise ValueError("Supporto annotato differente per " + sid)
    for group in ("bio", "robot"):
        if metrics[0]["negative_groups"][group]["denominator"] != metrics[1]["negative_groups"][group]["denominator"]:
            raise ValueError("Denominatore negativo differente.")
    rows = []
    costs = []
    for root, report, e, m in zip(roots, reports, evidence, metrics):
        row = {"method": report["method"], "best_epoch": report["training"]["best_epoch"],
               "threshold": m["threshold"], **m["global"]}
        for group in ("bio", "robot"):
            row.update({group + "_fp_rate": m["negative_groups"][group]["fp_rate"],
                        group + "_valid": m["negative_groups"][group]["denominator"]})
        rows.append(row)
        costs.append({"method": report["method"], "epoch_seconds_sum": e["timing"]["epoch_seconds_sum"],
                      "validation_seconds_sum": e["timing"]["validation_seconds_sum"],
                      "training_invocations_seconds_sum": e["timing"]["training_invocations_seconds_sum"],
                      "final_export_seconds": report["validation_export"]["inference_and_export_seconds"]})
    output.mkdir(parents=True)
    for name, records in (("metriche-globali.csv", rows), ("tempi.csv", costs)):
        with (output / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "split": "val", "site": "Slano",
              "same_common_config_and_initialization": True, "same_model_loss_cycle_and_geometry_sources": True,
              "same_order_all_20_epochs": True, "same_2000_updates_each": True,
              "same_50_ids_and_positive_negative_support_per_image": True,
              "same_bio_robot_denominators": True, "comparison": rows, "costs": costs,
              "B_minus_A_iou_percentage_points": 100 * (rows[1]["iou"] - rows[0]["iou"]),
              "reference_all_debris_iou": evidence[0]["trivial_all_debris_reference"]["iou"],
              "checkpoints": {r["method"]: r["checkpoint_sha256"] for r in reports},
              "source_sha256": sha256(Path(__file__)), "optimizer_updates": 0,
              "network_training_budget_consumed": 0,
              "limits": ["Un solo seed, sviluppo Slano; nessun risultato su Lokrum.",
                         "Soglie operative selezionate separatamente con la stessa regola; supporto robot nullo.",
                         "Tempi delle epoche misurati in sessioni diverse sulla stessa CPU, senza preflight iniziali."]}
    (output / "rapporto.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
