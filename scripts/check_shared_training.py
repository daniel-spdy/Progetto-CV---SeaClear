"""Collaudo C su fixture: alternanza, ripresa esatta, media e contratto di export."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import torch
from check_baseline import equal, make_package, write_manifest
from seaclear.baseline import sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/giorno-08-C-sintetico"))
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    output.mkdir(parents=True)
    # Ricrea la fixture e recupera il vero trainer precedente dalla consegna B.
    # Non richiede cartelle di prove private della copia di Daniel.
    archive = ROOT / "outputs/consegna-emilio-B-enhanced-finale.zip"
    receipt = json.loads((ROOT / "Documenti/evidenze/daniel/giorno-07-B-consegna.json").read_text(encoding="utf-8"))
    assert sha256(archive) == receipt["archive_sha256"]
    legacy = output / "precedente/code"
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith("code/src/") or name == "code/scripts/run_baseline.py":
                target = (output / "precedente" / name).resolve()
                assert target.is_relative_to((output / "precedente").resolve())
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(name))
    base = json.loads((ROOT / "configs/baseline_ab_cpu.json").read_text(encoding="utf-8"))
    package = output / "package"
    rows = make_package(package, base)
    canonical = legacy / "manifest-fixture.csv"
    write_manifest(canonical, rows)
    settings = dict(base, description="Collaudo portabile C con sole fixture e regressione sul trainer originale B.",
                    config_id="day8-synthetic-shared", synthetic_fixture=True,
                    development_manifest=str(canonical), development_manifest_sha256=sha256(canonical),
                    development_counts={"train": 6, "val": 3}, epochs=2,
                    expected_updates_per_epoch=3, maximum_updates_per_run=6,
                    initialization_checkpoint=str(ROOT / base["initialization_checkpoint"]),
                    initialization_receipt=str(ROOT / base["initialization_receipt"]))
    config = legacy / "config-fixture.json"
    config.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    commands = []

    def command(name, extra, *, method="C_SHARED", error=None, entrypoint=None):
        argv = [sys.executable, str(entrypoint or ROOT / "scripts/run_baseline.py"), "--method", method,
                "--config", str(config), "--data-root", str(package)] + extra
        p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
        (output / (name + ".log")).write_text(p.stdout + p.stderr, encoding="utf-8")
        commands.append({"name": name, "argv": argv, "returncode": p.returncode})
        if (error is None and p.returncode) or (error is not None and (not p.returncode or error not in p.stderr)):
            raise RuntimeError("Esito inatteso: " + name + "; consultare il log.")
        print("Verificato: " + name, flush=True)

    continuous, interrupted = output / "continuo", output / "ripreso"
    command("continuo", ["--train", "--output", str(continuous)])
    command("prima-epoca", ["--train", "--output", str(interrupted), "--stop-after-epoch", "1"])
    partial = torch.load(interrupted / "checkpoint_last.pt", map_location="cpu", weights_only=True)
    (interrupted / "checkpoint_best.pt").unlink()
    command("ripresa", ["--train", "--output", str(interrupted), "--resume", str(interrupted / "checkpoint_last.pt")])
    states = [torch.load(p / "checkpoint_last.pt", map_location="cpu", weights_only=True) for p in (continuous, interrupted)]
    bests = [torch.load(p / "checkpoint_best.pt", map_location="cpu", weights_only=True) for p in (continuous, interrupted)]
    assert equal(*states) and equal(*bests)
    updates = [b for e in states[0]["training_history"] for b in e["batches"] if "update" in b]
    assert all(b["view"] == ("C_RAW" if b["update"] % 2 else "C_ENHANCED") for b in updates)
    assert len(updates) == states[0]["updates"]
    assert any(b.get("skipped_no_valid_pixels") for e in states[0]["training_history"] for b in e["batches"])
    expected = min(states[0]["training_history"], key=lambda e: (-e["validation"]["iou"], e["epoch"]))
    assert bests[0]["selected_epoch"] == expected["epoch"] and expected["validation"]["selection_view"] == "C_MEAN"
    replay = output / "inferenza"
    command("inferenza", ["--predict-from", str(continuous / "checkpoint_best.pt"), "--output", str(replay)])
    reports = [json.loads((p / "report.json").read_text(encoding="utf-8")) for p in (continuous, replay)]
    roots = [ROOT / r["predictions_directory"] for r in reports]
    views = ("C_RAW", "C_ENHANCED", "C_MEAN")
    for view in views:
        for folder, suffix in (("probabilities", ".npy"), ("masks", ".png")):
            files = list((roots[0] / view / folder).glob("*" + suffix))
            assert len(files) == 3
            assert all(p.read_bytes() == (roots[1] / view / folder / p.name).read_bytes() for p in files)
    for p in (roots[0] / "C_RAW/probabilities").glob("*.npy"):
        a = np.load(p, allow_pickle=False)
        b = np.load(roots[0] / "C_ENHANCED/probabilities" / p.name, allow_pickle=False)
        mean = np.load(roots[0] / "C_MEAN/probabilities" / p.name, allow_pickle=False)
        assert mean.dtype == np.float32 and np.array_equal(mean, (a + b) * np.float32(.5))
    assert reports[1]["optimizer_updates_this_invocation"] == reports[1]["network_training_budget_consumed"] == 0
    # Confronto esatto con il RAW precedente alla modifica del ciclo condiviso.
    raw = output / "regressione-RAW"
    command("regressione-RAW", ["--train", "--output", str(raw)], method="A_RAW")
    new = torch.load(raw / "checkpoint_last.pt", map_location="cpu", weights_only=True)
    old_output = legacy / "outputs/RAW"
    command("trainer-precedente", ["--train", "--output", str(old_output)], method="A_RAW", entrypoint=legacy / "scripts/run_baseline.py")
    old = torch.load(old_output / "checkpoint_last.pt", map_location="cpu", weights_only=True)
    assert equal(new, old)
    command("checkpoint-C-come-RAW-rifiutato", ["--predict-from", str(continuous / "checkpoint_best.pt"),
                                               "--output", str(output / "metodo-errato")],
            method="A_RAW", error="Checkpoint migliore estraneo")
    changed = json.loads((ROOT / "configs/shared_views_cpu.json").read_text(encoding="utf-8"))
    changed["fusion"] = "mean_of_logits"
    changed_path = output / "config-errata.json"
    changed_path.write_text(json.dumps(changed), encoding="utf-8")
    rejected = output / "non-deve-partire"
    command("fusione-errata-rifiutata", ["--train", "--shared-config", str(changed_path), "--output", str(rejected)],
            error="Specifiche C diverse")
    assert not rejected.exists()
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "commands": commands,
              "exact_last_and_best_resume_equality": True, "missing_best_reconstructed": True,
              "partial_updates_before_resume": partial["updates"], "successful_update_parity_verified": True,
              "updates_by_view": dict(Counter(b["view"] for b in updates)),
              "invalid_batches_skipped_without_advancing_view": True,
              "checkpoint_selected_by_mean_iou": True, "float32_probability_mean_verified": True,
              "identical_probability_maps_on_replay": 9, "identical_masks_on_replay": 9,
              "RAW_exact_regression_against_previous_trainer": True,
              "wrong_method_and_wrong_fusion_rejected": True,
              "real_optimizer_updates": 0, "network_training_budget_consumed": 0,
              "source_sha256": {name: sha256(ROOT / name) for name in
                                ("scripts/run_baseline.py", "scripts/check_shared_training.py", "src/seaclear/shared_views.py", "src/seaclear/baseline.py")}}
    (output / "report.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "commands"}, indent=2))


if __name__ == "__main__":
    main()
