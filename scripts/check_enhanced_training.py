"""Collauda B su fixture: training, ripresa esatta, inferenza e ricetta vincolata.

I soli aggiornamenti avvengono sui PNG artificiali generati dal collaudo RAW.
Le stesse funzioni di ottimizzazione, selezione ed export servono ad A e B.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import torch

from check_baseline import equal, make_package, write_manifest
from seaclear.baseline import sha256
from seaclear.data import PilotDataset
from seaclear.enhancement import EnhancedDataset, load_recipe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/giorno-06-B-sintetico"))
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    output.mkdir(parents=True)
    base = json.loads((ROOT / "configs/baseline_ab_cpu.json").read_text(encoding="utf-8"))
    package = output / "package"
    rows = make_package(package, base)
    canonical = output / "manifest-congelato.csv"
    write_manifest(canonical, rows)
    config = dict(base, description="Collaudo B su sole fixture sintetiche, senza dati reali.",
                  config_id="day6-synthetic-enhanced", synthetic_fixture=True,
                  development_manifest=canonical.relative_to(ROOT).as_posix(),
                  development_manifest_sha256=sha256(canonical), development_counts={"train": 6, "val": 3},
                  epochs=2, expected_updates_per_epoch=3, maximum_updates_per_run=6)
    config_path = output / "config.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    commands = []

    def command(name, extra, *, method="B_ENHANCED", error=None):
        argv = [sys.executable, str(ROOT / "scripts/run_baseline.py"), "--method", method,
                "--config", str(config_path), "--data-root", str(package)] + extra
        process = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        (output / (name + ".log")).write_text(process.stdout + process.stderr, encoding="utf-8")
        commands.append({"name": name, "argv": argv, "returncode": process.returncode})
        if error is None and process.returncode != 0:
            raise RuntimeError("Collaudo fallito: " + name + "; consultare il log.")
        if error is not None and (process.returncode == 0 or error not in process.stderr):
            raise RuntimeError("Rifiuto inatteso: " + name + "; consultare il log.")
        print("Verificato: " + name, flush=True)

    raw = PilotDataset(package / "manifest.csv", split="train", size=256)
    enhanced = EnhancedDataset(raw, load_recipe(ROOT / "configs/enhancement_wb_clahe.json"))
    for i in range(len(raw)):
        a, b = raw[i], enhanced[i]
        assert all(np.array_equal(v, b[k]) for k, v in a.items() if k != "image")
    command("preflight", [])
    continuous, interrupted = output / "continuo", output / "ripreso"
    command("continuo", ["--train", "--output", str(continuous)])
    command("prima-epoca", ["--train", "--output", str(interrupted), "--stop-after-epoch", "1"])
    (interrupted / "checkpoint_best.pt").unlink()
    command("ripresa", ["--train", "--output", str(interrupted), "--resume", str(interrupted / "checkpoint_last.pt")])
    last = [torch.load(p / "checkpoint_last.pt", map_location="cpu", weights_only=True) for p in (continuous, interrupted)]
    best = [torch.load(p / "checkpoint_best.pt", map_location="cpu", weights_only=True) for p in (continuous, interrupted)]
    assert equal(*last) and equal(*best)
    assert last[0]["completed_epochs"] == 2 and last[0]["config"]["method"] == "B_ENHANCED"
    assert any(b.get("skipped_no_valid_pixels") for e in last[0]["training_history"] for b in e["batches"])
    replay = output / "inferenza"
    command("inferenza", ["--predict-from", str(continuous / "checkpoint_best.pt"), "--output", str(replay)])
    reports = [json.loads((p / "report.json").read_text(encoding="utf-8")) for p in (continuous, replay)]
    predictions = [ROOT / r["predictions_directory"] for r in reports]
    for folder, suffix in (("probabilities", ".npy"), ("masks", ".png")):
        files = list((predictions[0] / folder).glob("*" + suffix))
        assert len(files) == 3
        assert all(p.read_bytes() == (predictions[1] / folder / p.name).read_bytes() for p in files)
    assert reports[1]["optimizer_updates_this_invocation"] == reports[1]["network_training_budget_consumed"] == 0
    # Una variazione di correzione deve essere rifiutata prima di qualsiasi aggiornamento.
    changed = json.loads((ROOT / "configs/enhancement_wb_clahe.json").read_text(encoding="utf-8"))
    changed["clahe"]["clip_limit"] = 3.0
    changed_path = output / "ricetta-modificata.json"
    changed_path.write_text(json.dumps(changed), encoding="utf-8")
    rejected = output / "non-deve-partire"
    command("ricetta-diversa-rifiutata", ["--train", "--recipe", str(changed_path), "--output", str(rejected)],
            error="non coincide con quella congelata")
    assert not rejected.exists()
    command("metodo-diverso-rifiutato", ["--predict-from", str(continuous / "checkpoint_best.pt"),
                                         "--output", str(output / "metodo-errato")],
            method="A_RAW", error="Checkpoint migliore estraneo")
    command("sovrascrittura-rifiutata", ["--train", "--output", str(continuous)], error="Output esistente")
    command("ricetta-senza-metodo-rifiutata", ["--recipe", str(changed_path)],
            method="A_RAW", error="Specificare --method B_ENHANCED")
    # Anche RAW passa dallo stesso comando, senza modifiche alla configurazione effettiva.
    command("RAW", ["--train", "--output", str(output / "RAW")], method="A_RAW")
    raw_report = json.loads((output / "RAW/report.json").read_text(encoding="utf-8"))
    common = {k: v for k, v in last[0]["config"].items()
              if k not in {"enhancement_recipe", "enhancement_recipe_reference_sha256"}}
    common["method"] = "A_RAW"
    assert common == raw_report["config"]
    report = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "kind": "synthetic_enhanced_training_pipeline",
              "artifacts": output.relative_to(ROOT).as_posix(), "commands": commands,
              "exact_last_and_best_resume_equality": True, "missing_best_reconstructed": True,
              "identical_probability_maps": 3, "identical_binary_masks": 3,
              "same_data_masks_geometry_and_common_config_as_RAW": True,
              "changed_recipe_rejected_before_updates": True, "cross_method_checkpoint_rejected": True,
              "overwrite_rejected": True, "invalid_batches_skipped": True,
              "updates_per_path": last[0]["updates"], "real_optimizer_updates": 0,
              "network_training_budget_consumed": 0,
              "source_sha256": {name: sha256(ROOT / name) for name in
                                ("scripts/check_enhanced_training.py", "scripts/run_baseline.py",
                                 "src/seaclear/enhancement.py", "src/seaclear/baseline.py")}}
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "commands"}, indent=2))


if __name__ == "__main__":
    main()
