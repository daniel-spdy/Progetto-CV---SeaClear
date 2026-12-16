"""Verifica C completata, budget, viste, selezione, ripresa ed export indipendente."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
from PIL import Image
import torch
from torch.utils.data import DataLoader
from seaclear.baseline import select_threshold, sha256
from seaclear.data import PilotDataset
from seaclear.evaluate import original_probability
from seaclear.shared_views import VIEWS


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("outputs/C-shared-p12-cpu-v1-seed42"))
    args = parser.parse_args()
    run = ROOT / args.run
    report = load(run / "report.json")
    replay = load(run.with_name(run.name + "-inferenza-finale") / "report.json")
    last = torch.load(run / "checkpoint_last.pt", map_location="cpu", weights_only=True)
    best = torch.load(run / "checkpoint_best.pt", map_location="cpu", weights_only=True)
    cfg, history = last["config"], last["training_history"]
    assert report["status"] == "PASSED" and report["method"] == "C_SHARED"
    assert last["completed_epochs"] == 20 and last["updates"] == 2000
    assert cfg == load(ROOT / "Documenti/evidenze/daniel/giorno-08-C-prima-epoca.json")["run_report"]["config"]
    initial = torch.load(ROOT / cfg["initialization_checkpoint"], map_location="cpu", weights_only=True)
    assert all(torch.equal(v, initial["model_state"][k]) for k, v in last["model_state"].items() if k.startswith("encoder."))
    assert any(not torch.equal(v, initial["model_state"][k]) for k, v in last["model_state"].items() if not k.startswith("encoder."))
    assert all(v["step"].item() == 2000 for v in last["optimizer_state"]["state"].values())
    common = {k: v for k, v in cfg.items() if k not in {"shared_views", "enhancement_recipe", "enhancement_recipe_reference_sha256"}}
    common["method"] = "A_RAW"
    reference = load(ROOT / "Documenti/evidenze/daniel/giorno-05-A-finale.json")["run_report"]
    assert common == reference["config"]
    for name in ("src/seaclear/model.py", "src/seaclear/data.py", "src/seaclear/train.py", "src/seaclear/predict.py", "src/seaclear/evaluate.py"):
        assert report["source_sha256"][name] == reference["source_sha256"][name]
    approved = load(ROOT / "Documenti/evidenze/daniel/giorno-08-C-verifica-sintetica.json")
    for name in ("scripts/run_baseline.py", "src/seaclear/shared_views.py", "src/seaclear/baseline.py"):
        assert report["source_sha256"][name] == approved["source_sha256"][name] == sha256(ROOT / name)
    dataset = PilotDataset(ROOT / "outputs/sviluppo-ricevuto/manifest.csv", split="train", size=256)
    sampler = DataLoader([r["sample_id"] for r in dataset.rows], batch_size=2, shuffle=True,
                         generator=torch.Generator().manual_seed(cfg["seed"]), num_workers=0)
    records = []
    assert [e["epoch"] for e in history] == list(range(1, 21))
    for epoch in history:
        batches = epoch["batches"]
        assert [b["sample_ids"] for b in batches] == [list(b) for b in sampler]
        assert len({sid for b in batches for sid in b["sample_ids"]}) == 200
        records.extend(batches)
    assert [b["update"] for b in records] == list(range(1, 2001))
    assert all(math.isfinite(b["loss"]["total"]) and b["view"] == ("C_RAW" if b["update"] % 2 else "C_ENHANCED") for b in records)
    views = Counter(b["view"] for b in records)
    assert views == {"C_RAW": 1000, "C_ENHANCED": 1000}
    selected_epoch = min(history, key=lambda e: (-e["validation"]["iou"], e["epoch"]))
    assert best["selected_epoch"] == selected_epoch["epoch"] and best["iou_at_0_5"] == selected_epoch["validation"]["iou"]
    assert all(torch.equal(v, best["model_state"][k]) for k, v in last["baseline_state"]["model_state"].items())
    grid = load(run / "thresholds.json")
    assert [g["threshold"] for g in grid] == cfg["threshold_selection"]["grid"]
    thresholds = {view: select_threshold([g["views"][view] for g in grid])["threshold"] for view in VIEWS}
    assert thresholds == report["selected_thresholds"] == best["selected_thresholds"]
    assert thresholds["C_MEAN"] == best["selected_threshold"]
    assert replay["status"] == "PASSED" and replay["optimizer_updates_this_invocation"] == replay["network_training_budget_consumed"] == 0
    assert replay["checkpoint_sha256"] == report["checkpoint_sha256"] == sha256(run / "checkpoint_best.pt")
    assert replay["selected_thresholds"] == thresholds
    val = PilotDataset(ROOT / "outputs/sviluppo-ricevuto/manifest.csv", split="val", size=256)
    pred, repeated = ROOT / report["predictions_directory"], ROOT / replay["predictions_directory"]
    totals = {view: {k: 0 for k in ("tp", "fp", "fn", "tn")} for view in VIEWS}
    half = {view: dict(v) for view, v in totals.items()}
    full_positive = {view: 0 for view in VIEWS}
    full_pixels = 0
    for view in VIEWS:
        with (pred / view / "index.csv").open(encoding="utf-8", newline="") as f:
            index = list(csv.DictReader(f))
        assert len(index) == 50 and {r["sample_id"] for r in index} == {r["sample_id"] for r in val.rows}
    for row, sample in zip(val.rows, val):
        name = row["sample_id"] + ".npy"
        maps = {v: np.load(pred / v / "probabilities" / name, allow_pickle=False) for v in VIEWS}
        assert np.array_equal(maps["C_MEAN"], (maps["C_RAW"] + maps["C_ENHANCED"]) * np.float32(.5))
        target = np.asarray(Image.open(val.root / row["mask_path"])).astype(bool)
        valid = np.asarray(Image.open(val.root / row["valid_path"])).astype(bool)
        full_pixels += target.size
        for view in VIEWS:
            values = maps[view]
            assert values.dtype == np.float32 and values.shape == (256, 256) and np.isfinite(values).all()
            assert (pred / view / "probabilities" / name).read_bytes() == (repeated / view / "probabilities" / name).read_bytes()
            p = original_probability(values, sample["original_hw"], sample["resized_hw"], sample["padding_ltrb"], 256)
            for threshold, counts in ((thresholds[view], totals[view]), (.5, half[view])):
                binary = p >= threshold
                for key, mask in {"tp": binary & target, "fp": binary & ~target, "fn": ~binary & target, "tn": ~binary & ~target}.items():
                    counts[key] += int((mask & valid).sum())
            maskpath = Path(view) / "masks" / (row["sample_id"] + ".png")
            assert (pred / maskpath).read_bytes() == (repeated / maskpath).read_bytes()
            assert np.array_equal(np.asarray(Image.open(pred / maskpath)), (p >= thresholds[view]).astype(np.uint8))
            full_positive[view] += int((p >= thresholds[view]).sum())
    metrics = {view: load(run.with_name(run.name + "-valutazione-finale") / view / "metriche.json") for view in VIEWS}
    for view in VIEWS:
        assert metrics[view]["threshold"] == thresholds[view]
        assert totals[view] == {k: metrics[view]["global"][k] for k in totals[view]}
        assert half[view] == {k: selected_epoch["validation"]["views"][view][k] for k in half[view]}
    comparison = []
    for evidence in ("giorno-05-A-finale.json", "giorno-07-B-finale.json"):
        previous = load(ROOT / "Documenti/evidenze/daniel" / evidence)
        comparison.append({"method": previous["run_report"]["method"], "best_epoch": previous["run_report"]["training"]["best_epoch"],
                           "threshold": previous["metrics"]["threshold"], **previous["metrics"]["global"],
                           "bio_fp_rate": previous["metrics"]["negative_groups"]["bio"]["fp_rate"],
                           "robot_fp_rate": previous["metrics"]["negative_groups"]["robot"]["fp_rate"]})
    for view in VIEWS:
        comparison.append({"method": view, "best_epoch": best["selected_epoch"], "threshold": thresholds[view],
                           **metrics[view]["global"], "bio_fp_rate": metrics[view]["negative_groups"]["bio"]["fp_rate"],
                           "robot_fp_rate": metrics[view]["negative_groups"]["robot"]["fp_rate"]})
    with (run / "confronto-ABC.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(comparison[0]))
        writer.writeheader()
        writer.writerows(comparison)
    events = [json.loads(line) for p in run.glob("batches-*.jsonl") for line in p.read_text().splitlines()]
    timings = {e["epoch"]: e for e in events if e.get("event") == "epoch_completed"}
    assert len(timings) == 20
    with (run / "curve-epoche.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("epoch", "mean_train_loss", "raw_iou_0_5", "enhanced_iou_0_5", "mean_iou_0_5", "epoch_seconds"))
        for e in history:
            writer.writerow((e["epoch"], sum(b["loss"]["total"] for b in e["batches"]) / 100,
                             *(e["validation"]["views"][v]["iou"] for v in VIEWS), timings[e["epoch"]]["epoch_seconds"]))
    invocations = [load(p) for p in run.glob("invocation-*.json")]
    assert sum(r["network_training_budget_consumed"] for r in invocations) == 1
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "run_report": report, "replay_report": replay,
              "verification": {"completed_epochs": 20, "updates": 2000, "updates_by_view": dict(views),
                               "order_matches_seed_all_epochs": True, "same_common_config_as_A_B": True,
                               "encoder_and_buffers_unchanged": True, "adam_steps": 2000,
                               "best_shared_checkpoint_and_three_thresholds_verified": True,
                               "float32_mean_verified_for_all_50_maps": True,
                               "identical_probability_maps": 150, "identical_masks": 150,
                               "independent_counts_match_selected_and_0_5": True,
                               "runtime_sources_match_synthetic_checks": True},
              "metrics": metrics, "comparison": comparison,
              "foreground_fraction_full_images": {v: full_positive[v] / full_pixels for v in VIEWS},
              "timing": {"epoch_seconds_sum": sum(e["epoch_seconds"] for e in timings.values()),
                                              "validation_seconds_sum": sum(e["validation_seconds"] for e in timings.values()),
                                              "invocations_seconds_sum": sum(r["seconds_this_invocation"] for r in invocations)},
              "checkpoints": {p.name: {"sha256": sha256(p), "bytes": p.stat().st_size} for p in (run / "checkpoint_last.pt", run / "checkpoint_best.pt")},
              "budget_total_consumed": 5, "budget_remaining": 1, "new_runs_in_verification": 0,
              "test_opened": False, "source_sha256": sha256(Path(__file__))}
    (ROOT / "Documenti/evidenze/daniel/giorno-09-C-finale.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASSED", "best_epoch": best["selected_epoch"], "thresholds": thresholds,
                      "metrics": {v: metrics[v]["global"] for v in VIEWS}, "timing": result["timing"]}, indent=2))


if __name__ == "__main__":
    main()
