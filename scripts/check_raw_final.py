"""Verifica A o B completata, selezione, costi e nuova inferenza senza aggiornamenti.

Controlla anche l'ordine reale dei 20 passaggi su Bistrina rispetto al sampler
con seed fissato, cosi la ripresa non puo nascondere la ripetizione dell'epoca 1.
Le metriche sono ricalcolate dalle probabilita nella geometria originale.
"""

import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from PIL import Image
import torch
from torch.utils.data import DataLoader

from seaclear.baseline import sha256
from seaclear.evaluate import original_probability


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("outputs/A-raw-p12-cpu-v1-seed42"))
    parser.add_argument("--first-epoch-evidence", type=Path)
    parser.add_argument("--evidence-output", type=Path)
    args = parser.parse_args()
    run = ROOT / args.run
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    method = report["method"]
    if method not in {"A_RAW", "B_ENHANCED"}:
        raise ValueError("Metodo della corsa non riconosciuto.")
    is_enhanced = method == "B_ENHANCED"
    replay = json.loads(run.with_name(run.name + "-inferenza-finale").joinpath("report.json").read_text(encoding="utf-8"))
    evaluation = run.with_name(run.name + "-valutazione-finale")
    metrics = json.loads((evaluation / "metriche.json").read_text(encoding="utf-8"))
    last = torch.load(run / "checkpoint_last.pt", map_location="cpu", weights_only=True)
    best = torch.load(run / "checkpoint_best.pt", map_location="cpu", weights_only=True)
    config = last["config"]
    if report["status"] != "PASSED" or config["epochs"] != 20 or last["completed_epochs"] != 20 or last["updates"] != 2000:
        raise ValueError("La corsa non risulta completata con il budget fissato.")
    history = last["training_history"]
    if [e["epoch"] for e in history] != list(range(1, 21)):
        raise ValueError("Cronologia delle epoche incompleta o duplicata.")
    initial = torch.load(ROOT / config["initialization_checkpoint"], map_location="cpu", weights_only=True)
    if not all(torch.equal(value, initial["model_state"][key]) for key, value in last["model_state"].items() if key.startswith("encoder.")):
        raise ValueError("Encoder o buffer modificati durante A.")
    if not all(s["step"].item() == 2000 for s in last["optimizer_state"]["state"].values()):
        raise ValueError("Stato Adam non corrispondente a 2000 aggiornamenti.")
    first_path = args.first_epoch_evidence or Path("Documenti/evidenze/daniel/" +
                 ("giorno-06-B-prima-epoca.json" if is_enhanced else "giorno-04-A-prima-epoca.json"))
    first = json.loads((ROOT / first_path).read_text(encoding="utf-8"))
    if first["run_report"]["config"] != config:
        raise ValueError("Configurazione cambiata rispetto alla prima epoca.")
    if is_enhanced:
        reference = json.loads((ROOT / "Documenti/evidenze/daniel/giorno-05-A-finale.json").read_text(encoding="utf-8"))["run_report"]
        common = {k: v for k, v in config.items() if k not in {"enhancement_recipe", "enhancement_recipe_reference_sha256"}}
        common["method"] = "A_RAW"
        if common != reference["config"] or not report["comparison_with_A"]["common_config_matches_A"]:
            raise ValueError("Il confronto B/A non mantiene i parametri comuni.")
        for name, digest in reference["source_sha256"].items():
            if name.startswith("src/") and report["source_sha256"].get(name) != digest:
                raise ValueError("Modello, loss, ciclo o geometria condivisi modificati rispetto ad A: " + name)
    with (ROOT / "outputs/sviluppo-ricevuto/manifest.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    train_ids = [r["sample_id"] for r in rows if r["split"] == "train"]
    generator = torch.Generator().manual_seed(config["seed"])
    order_loader = DataLoader(train_ids, batch_size=config["batch_size"], shuffle=True, generator=generator, num_workers=0)
    updates = []
    for epoch in history:
        expected = [sid for batch in order_loader for sid in batch]
        actual = [sid for b in epoch["batches"] for sid in b["sample_ids"]]
        if expected != actual or len(actual) != 200 or len(set(actual)) != 200:
            raise ValueError("Ordine dei campioni incoerente con il seed alla epoca " + str(epoch["epoch"]))
        if any(b.get("skipped_no_valid_pixels") for b in epoch["batches"]):
            raise ValueError("Batch saltati inattesi sul campione verificato.")
        updates.extend(b["update"] for b in epoch["batches"])
        if not all(math.isfinite(b["loss"]["total"]) for b in epoch["batches"]):
            raise ValueError("Loss non finita nella cronologia.")
    if updates != list(range(1, 2001)):
        raise ValueError("Aggiornamenti ripetuti o mancanti nella ripresa.")
    expected_best = min(history, key=lambda e: (-e["validation"]["iou"], e["epoch"]))
    if best["selected_epoch"] != expected_best["epoch"] or best["iou_at_0_5"] != expected_best["validation"]["iou"]:
        raise ValueError("Scelta del migliore non corrispondente alla regola fissata.")
    if not all(torch.equal(value, best["model_state"][key]) for key, value in last["baseline_state"]["model_state"].items()):
        raise ValueError("File migliore diverso dallo stato custodito nell'ultimo.")
    grid = json.loads((run / "thresholds.json").read_text(encoding="utf-8"))
    if [r["threshold"] for r in grid] != config["threshold_selection"]["grid"]:
        raise ValueError("Griglia diversa da quella fissata.")
    selected = min(grid, key=lambda r: (-r["iou"], round(abs(r["threshold"] - 0.5), 12), r["threshold"]))
    threshold = best["selected_threshold"]
    if selected["threshold"] != threshold or metrics["threshold"] != threshold:
        raise ValueError("Soglia esportata non corrispondente alla griglia.")
    predictions = ROOT / report["predictions_directory"]
    repeated = ROOT / replay["predictions_directory"]
    if replay["optimizer_updates_this_invocation"] != 0 or replay["checkpoint_sha256"] != sha256(run / "checkpoint_best.pt"):
        raise ValueError("Nuova inferenza non valida.")
    by_id = {r["sample_id"]: r for r in rows if r["split"] == "val"}
    index = list(csv.DictReader((predictions / "index.csv").open(encoding="utf-8", newline="")))
    if len(index) != 50 or {r["sample_id"] for r in index} != set(by_id):
        raise ValueError("Indice Slano incompleto o duplicato.")
    count = {k: 0 for k in ("tp", "fp", "fn", "tn")}
    count_half = dict(count)
    negative = {g: {"fp": 0, "denominator": 0} for g in ("bio", "robot")}
    package = ROOT / "outputs/sviluppo-ricevuto"
    foreground, all_pixels = 0, 0
    for item in index:
        row = by_id[item["sample_id"]]
        path = predictions / item["probability_path"]
        if sha256(path) != sha256(repeated / item["probability_path"]):
            raise ValueError("Probabilita non identiche dopo nuova inferenza.")
        probability = np.load(path, allow_pickle=False)
        if probability.dtype != np.float32 or probability.shape != (256, 256):
            raise ValueError("Probabilita non conformi.")
        # La geometria e quella registrata dal lettore e dall'esportatore comune.
        metadata = next(g for g in report["validation_export"]["geometry"] if g["sample_id"] == item["sample_id"])
        p = original_probability(probability, metadata["original_hw"], metadata["resized_hw"], metadata["padding_ltrb"], 256)
        target = np.asarray(Image.open(package / row["mask_path"])).astype(bool)
        valid = np.asarray(Image.open(package / row["valid_path"])).astype(bool)
        for t, totals in ((threshold, count), (0.5, count_half)):
            pred = p >= t
            for name, mask in {"tp": pred & target, "fp": pred & ~target, "fn": ~pred & target, "tn": ~pred & ~target}.items():
                totals[name] += int((mask & valid).sum())
        for group in negative:
            support = np.asarray(Image.open(package / row[group + "_path"])).astype(bool) & valid
            negative[group]["denominator"] += int(support.sum())
            negative[group]["fp"] += int(((p >= threshold) & support).sum())
        mask_name = "masks/" + item["sample_id"] + ".png"
        mask = np.asarray(Image.open(predictions / mask_name))
        if not np.array_equal(mask, (p >= threshold).astype(np.uint8)) or sha256(predictions / mask_name) != sha256(repeated / mask_name):
            raise ValueError("Maschera non coerente o non riproducibile.")
        foreground += int(mask.sum())
        all_pixels += mask.size
    if count != {k: metrics["global"][k] for k in count} or count_half != {k: expected_best["validation"][k] for k in count_half}:
        raise ValueError("Conteggi indipendenti diversi da validation o valutatore.")
    for group, values in negative.items():
        if any(values[k] != metrics["negative_groups"][group][k] for k in values):
            raise ValueError("Supporto o falsi positivi incoerenti per " + group)
    events = [json.loads(line) for p in run.glob("batches-*.jsonl") for line in p.read_text(encoding="utf-8").splitlines()]
    epoch_events = {e["epoch"]: e for e in events if e.get("event") == "epoch_completed"}
    if set(epoch_events) != set(range(1, 21)):
        raise ValueError("Tempi di epoca mancanti.")
    with (run / "curve-epoche.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("epoch", "updates_cumulative", "train_loss_mean_batches", "val_iou_at_0_5", "epoch_seconds", "validation_seconds"))
        for e in history:
            writer.writerow((e["epoch"], e["batches"][-1]["update"], sum(b["loss"]["total"] for b in e["batches"]) / len(e["batches"]),
                             e["validation"]["iou"], epoch_events[e["epoch"]]["epoch_seconds"], epoch_events[e["epoch"]]["validation_seconds"]))
    baseline = first["trivial_all_debris_reference"]["iou"]
    memory_path = ROOT / ("outputs/verifiche/giorno-07-B-memoria-osservata.json" if is_enhanced
                          else "outputs/verifiche/giorno-05-A-memoria-osservata.json")
    invocations = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(run.glob("invocation-*.json"))]
    training_invocations = [r for r in invocations if not r["prediction_only"]]
    if sum(r["network_training_budget_consumed"] for r in training_invocations) != 1:
        raise ValueError("Il conteggio delle invocazioni non descrive una sola corsa.")
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "method": method, "run_report": report, "replay_report": replay,
              "environment_verified": {"python": platform.python_version(), "platform": platform.platform(),
                                       "executable": sys.executable,
                                       "scope": "Verifica con lo stesso interprete .venv usato per la corsa."},
              "verification": {"completed_epochs": 20, "optimizer_updates_total": 2000,
                               "order_matches_seed_all_20_epochs": True, "same_config_as_epoch_1": True,
                               "encoder_and_buffers_unchanged": True, "adam_steps": 2000,
                               "best_epoch_rule_verified": True, "threshold_rule_verified": True,
                               "identical_probability_maps": 50, "identical_binary_masks": 50,
                               "independent_counts_match_at_selected_threshold_and_0_5": True},
              "checkpoints": {p.name: {"sha256": sha256(p), "bytes": p.stat().st_size} for p in (run / "checkpoint_last.pt", run / "checkpoint_best.pt")},
              "metrics": metrics, "threshold_grid": grid,
              "trivial_all_debris_reference": {"iou": baseline, "difference_percentage_points": 100 * (metrics["global"]["iou"] - baseline)},
              "foreground_fraction_full_images": foreground / all_pixels,
              "timing": {"epoch_seconds_sum": sum(e["epoch_seconds"] for e in epoch_events.values()),
                         "validation_seconds_sum": sum(e["validation_seconds"] for e in epoch_events.values()),
                         "training_invocations_seconds_sum": sum(r["seconds_this_invocation"] for r in training_invocations),
                         "training_invocations_count": len(training_invocations),
                         "scope": "Somma epoche: training, validation e salvataggio, esclusi preflight, export finale e ricerca soglia. Somma invocazioni: include export e ricerca soglia, esclude preparazione iniziale."},
              "observed_memory": json.loads(memory_path.read_text(encoding="utf-8-sig")) if memory_path.exists() else None,
              "budget_rete": {"total_consumed": 4 if is_enhanced else 3, "limit": 6,
                              "remaining": 2 if is_enhanced else 3, "new_runs_this_resume": 0},
              "verification_source_sha256": {name: sha256(ROOT / name) for name in ("scripts/check_raw_final.py", "scripts/evaluate_pilot.py")},
              "limits": ["Solo sviluppo Slano; test Lokrum non eseguito.",
                         "Soli pixel annotati non ambigui e supporto robot nullo in validation."]}
    destination = args.evidence_output or Path("Documenti/evidenze/daniel/" +
                  ("giorno-07-B-finale.json" if is_enhanced else "giorno-05-A-finale.json"))
    (ROOT / destination).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "best_epoch": best["selected_epoch"], "selected_threshold": threshold,
                      "metrics": metrics["global"], "verification": result["verification"], "timing": result["timing"]}, indent=2))


if __name__ == "__main__":
    main()
