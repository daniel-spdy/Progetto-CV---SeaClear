"""Verifica A RAW dall'ingresso all'inferenza usando esclusivamente fixture.

Le immagini sintetiche usano siti e campi del contratto per esercitare lo
stesso lettore; provenienza e versione le identificano senza ambiguita come
artificiali. Nessun JPEG o annotazione reale viene usato per gli aggiornamenti.
"""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from PIL import Image
import torch

from seaclear.baseline import config_checksum_matches, preflight, select_threshold, sha256
from seaclear.data import PilotDataset
from seaclear.evaluate import original_probability


def write_manifest(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def make_package(root, base):
    """Produce 6 train e 3 val, con negativi, padding e batch interamente ignorati."""
    root.mkdir()
    (root / "data").mkdir()
    rows = []
    shapes = [(80, 160), (160, 80), (63, 100)]
    for split, count in (("train", 6), ("val", 3)):
        for index in range(count):
            height, width = shapes[index % len(shapes)]
            sid = f"synthetic_{split}_{index:02d}"
            target = np.zeros((height, width), dtype=np.uint8)
            if index == 0:
                target[height // 4:3 * height // 4, width // 4:3 * width // 4] = 1
            valid = np.ones_like(target) if index < 2 else np.zeros_like(target)
            bio = ((target == 0) & (valid == 1)).astype(np.uint8)
            rgb = np.broadcast_to(np.array([0, 128, 255], dtype=np.uint8), (height, width, 3)).copy()
            paths = {"path": f"data/{sid}.png", "mask_path": f"data/{sid}_target.png",
                     "valid_path": f"data/{sid}_valid.png", "bio_path": f"data/{sid}_bio.png",
                     "robot_path": f"data/{sid}_robot.png", "conflict_path": f"data/{sid}_conflict.png"}
            for key, array in (("path", rgb), ("mask_path", target), ("valid_path", valid),
                               ("bio_path", bio), ("robot_path", np.zeros_like(target)),
                               ("conflict_path", np.zeros_like(target))):
                Image.fromarray(array).save(root / paths[key])
            site = "Bistrina" if split == "train" else "Slano"
            rows.append({"sample_id": sid, **paths, "source_image_id": str(len(rows)),
                         "group_id": site, "split": split, "site": site, "camera": "SYNTHETIC",
                         "source_url": "synthetic://fixture", "license": "synthetic_project_fixture",
                         "label_path": "", "dataset_version": "synthetic-baseline-v1",
                         "validity_policy": base["validity_policy"]})
    write_manifest(root / "manifest.csv", rows)
    receipt = {p.relative_to(root).as_posix(): sha256(p) for p in root.rglob("*") if p.is_file()}
    (root / "receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return rows


def equal(a, b):
    if isinstance(a, torch.Tensor):
        return torch.equal(a, b)
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/check_baseline_day4.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    settings = json.loads((ROOT / args.config).read_text(encoding="utf-8"))
    output = (ROOT / (args.output or settings["artifact_root"])).resolve()
    if not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Destinazione esterna a outputs/.")
    output.mkdir(parents=True, exist_ok=False)
    base = json.loads((ROOT / settings["base_config"]).read_text(encoding="utf-8"))
    approved = json.loads((ROOT / base["day3_review"]).read_text(encoding="utf-8"))
    normalized = (ROOT / settings["base_config"]).read_bytes().replace(b"\r\n", b"\n")
    checksum_probe = output / "checksum-probe.json"
    for data in (normalized, normalized.replace(b"\n", b"\r\n")):
        checksum_probe.write_bytes(data)
        assert config_checksum_matches(checksum_probe, approved["fixed_config_sha256"])
    checksum_probe.write_bytes(normalized.replace(b'"epochs": 20', b'"epochs": 21'))
    assert not config_checksum_matches(checksum_probe, approved["fixed_config_sha256"])
    package = output / "package"
    rows = make_package(package, base)
    canonical = output / "frozen-development.csv"
    write_manifest(canonical, rows)
    config = dict(base, description=settings["description"], config_id="day4-synthetic-baseline",
                  synthetic_fixture=True, development_manifest=canonical.relative_to(ROOT).as_posix(),
                  development_manifest_sha256=sha256(canonical), development_counts={"train": 6, "val": 3},
                  epochs=settings["epochs"], expected_updates_per_epoch=3, maximum_updates_per_run=3 * settings["epochs"])
    config_path = output / "effective_config.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    checked = preflight(package, config, ROOT)

    # Costanti analitiche: il padding RGB e nero prima della normalizzazione,
    # mentre target e validita conservano i valori discreti del lettore condiviso.
    geometry = []
    dataset = PilotDataset(package / "manifest.csv", split="train", size=256, mean=config["mean"], std=config["std"])
    for index in range(3):
        sample = dataset[index]
        left, top, right, bottom = map(int, sample["padding_ltrb"])
        support = np.zeros((256, 256), dtype=bool)
        support[top:256 - bottom, left:256 - right] = True
        expected = (np.array([0, 128, 255], dtype=np.float32) / 255 - config["mean"]) / config["std"]
        np.testing.assert_allclose(sample["image"][:, support], np.broadcast_to(expected[:, None], (3, int(support.sum()))), atol=1e-6)
        padded = -np.asarray(config["mean"]) / config["std"]
        np.testing.assert_allclose(sample["image"][:, ~support], np.broadcast_to(padded[:, None], (3, int((~support).sum()))), atol=1e-6)
        assert not sample["valid"][~support].any()
        assert set(np.unique(sample["target"])) <= {0, 1}
        probability = np.ones((256, 256), dtype=np.float32)
        probability[support] = 0.25
        restored = original_probability(probability, sample["original_hw"], sample["resized_hw"], sample["padding_ltrb"], 256)
        assert restored.shape == tuple(sample["original_hw"]) and np.all(restored == 0.25)
        if index == 0:
            expected_target = np.zeros((256, 256), dtype=np.int64)
            expected_target[96:160, 64:192] = 1
            assert np.array_equal(sample["target"], expected_target)
        geometry.append({"sample_id": sample["sample_id"], "original_hw": sample["original_hw"].tolist(),
                         "resized_hw": sample["resized_hw"].tolist(), "padding_ltrb": sample["padding_ltrb"].tolist()})
    assert geometry[2]["padding_ltrb"] == [0, 47, 0, 48]

    def command(name, extra, *, config_file=config_path, data=package, expect_success=True, required_error=None):
        process = subprocess.run([sys.executable, str(ROOT / "scripts/run_baseline.py"),
                                  "--config", str(config_file), "--data-root", str(data)] + extra,
                                 cwd=ROOT, capture_output=True, text=True)
        (output / (name + ".log")).write_text(process.stdout + process.stderr, encoding="utf-8")
        if (process.returncode == 0) != expect_success:
            raise RuntimeError("Esito inatteso: " + name + "; consultare il log.")
        if required_error is not None and required_error not in process.stderr:
            raise AssertionError("Rifiuto per un motivo diverso da quello atteso: " + name)

    command("preflight", [])
    continuous, interrupted = output / "continuous", output / "interrupted"
    command("continuous", ["--train", "--output", str(continuous)])
    command("partial", ["--train", "--output", str(interrupted), "--stop-after-epoch", "1"])
    # Simuliamo un'interruzione tra checkpoint ultimo e file migliore derivato.
    (interrupted / "checkpoint_best.pt").unlink()
    command("resumed", ["--train", "--output", str(interrupted), "--resume", str(interrupted / "checkpoint_last.pt")])
    states = [torch.load(p / "checkpoint_last.pt", map_location="cpu", weights_only=True) for p in (continuous, interrupted)]
    assert equal(*states)
    best_states = [torch.load(p / "checkpoint_best.pt", map_location="cpu", weights_only=True) for p in (continuous, interrupted)]
    assert equal(*best_states)
    history = states[0]["training_history"]
    assert any(b.get("skipped_no_valid_pixels") for e in history for b in e["batches"])
    assert states[0]["updates"] == sum("update" in b for e in history for b in e["batches"])
    expected_best = min(history, key=lambda e: (-e["validation"]["iou"], e["epoch"]))
    assert best_states[0]["selected_epoch"] == expected_best["epoch"]
    assert best_states[0]["iou_at_0_5"] == expected_best["validation"]["iou"]
    assert select_threshold([{"threshold": 0.45, "iou": 0.3}, {"threshold": 0.55, "iou": 0.3}])["threshold"] == 0.45
    assert select_threshold([{"threshold": 0.45, "iou": 0.3}, {"threshold": 0.5, "iou": 0.3}])["threshold"] == 0.5

    (interrupted / "checkpoint_best.pt").unlink()
    command("finalization_recovered", ["--train", "--output", str(interrupted),
                                      "--resume", str(interrupted / "checkpoint_last.pt")])
    finalized = json.loads((interrupted / "report.json").read_text(encoding="utf-8"))
    assert finalized["optimizer_updates_this_invocation"] == 0
    assert equal(best_states[1], torch.load(interrupted / "checkpoint_best.pt", map_location="cpu", weights_only=True))

    replay = output / "replay"
    command("inference", ["--predict-from", str(continuous / "checkpoint_best.pt"), "--output", str(replay)])
    reports = [json.loads((p / "report.json").read_text(encoding="utf-8")) for p in (continuous, replay)]
    pred_dirs = [ROOT / r["predictions_directory"] for r in reports]
    for p in (pred_dirs[0] / "probabilities").glob("*.npy"):
        assert p.read_bytes() == (pred_dirs[1] / "probabilities" / p.name).read_bytes()
    assert reports[1]["optimizer_updates_this_invocation"] == 0

    # Controllo indipendente dei conteggi di validation a 0,5 dalle probabilita esportate.
    total = {k: 0 for k in ("tp", "fp", "fn", "tn")}
    val = PilotDataset(package / "manifest.csv", split="val", size=256)
    for row, sample in zip(val.rows, val):
        p = np.load(pred_dirs[0] / "probabilities" / (row["sample_id"] + ".npy"), allow_pickle=False)
        p = original_probability(p, sample["original_hw"], sample["resized_hw"], sample["padding_ltrb"], 256)
        target = np.asarray(Image.open(package / row["mask_path"])).astype(bool)
        valid = np.asarray(Image.open(package / row["valid_path"])).astype(bool)
        pred = p >= 0.5
        for key, mask in {"tp": pred & target, "fp": pred & ~target, "fn": ~pred & target, "tn": ~pred & ~target}.items():
            total[key] += int((mask & valid).sum())
    assert total == {k: expected_best["validation"][k] for k in total}

    negatives = {}
    for kind in ("missing_mask", "bad_hash", "bad_policy", "test_site", "external_path"):
        clone = output / ("invalid-" + kind)
        shutil.copytree(package, clone)
        changed = [dict(r) for r in rows]
        receipt = json.loads((clone / "receipt.json").read_text())
        if kind == "missing_mask":
            (clone / rows[0]["mask_path"]).unlink()
        elif kind in {"bad_hash", "bad_policy"}:
            path = clone / rows[0]["valid_path"]
            array = np.asarray(Image.open(path)).copy()
            array[0, 0] = 0
            Image.fromarray(array).save(path)
            if kind == "bad_policy":
                receipt[rows[0]["valid_path"]] = sha256(path)
        elif kind == "test_site":
            changed[-1]["site"] = "Lokrum"
            write_manifest(clone / "manifest.csv", changed)
            receipt["manifest.csv"] = sha256(clone / "manifest.csv")
        else:
            receipt["../outside.png"] = "0" * 64
        (clone / "receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
        try:
            preflight(clone, config, ROOT)
        except (ValueError, FileNotFoundError):
            negatives[kind] = True
        else:
            raise AssertionError("Pacchetto incoerente accettato: " + kind)
    blocked = output / "real-training-must-not-start"
    command("real_pilot_rejected", ["--train", "--output", str(blocked)],
            config_file=ROOT / settings["base_config"], data=ROOT / "outputs/pilota-ricevuto", expect_success=False,
            required_error="ID mancanti")
    assert not blocked.exists()
    command("overwrite_rejected", ["--train", "--output", str(continuous)], expect_success=False)
    sources = ("scripts/check_baseline.py", "scripts/run_baseline.py", "src/seaclear/baseline.py", "src/seaclear/train.py", args.config.as_posix())
    report = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "kind": "synthetic_raw_baseline_pipeline",
              "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_sha256": {name: sha256(ROOT / name) for name in sources},
              "settings": settings, "preflight": checked, "geometry_cases": geometry,
              "normalization_and_alignment_verified": True, "exact_resume_state_equality": True,
              "configuration_newlines_verified": True,
              "best_checkpoint_reconstructed_after_missing_file": True,
              "finalization_recovered_without_updates": True,
              "best_epoch": best_states[0]["selected_epoch"], "validation_counts_independently_verified": total,
              "threshold_tie_break_verified": True, "checkpoint_inference_identical": True,
              "invalid_packages_rejected": negatives, "pilot_cannot_start_official_A": True,
              "overwrite_rejected": True, "updates_per_path": states[0]["updates"],
              "real_optimizer_updates": 0, "network_training_budget_consumed": 0,
              "artifacts": output.relative_to(ROOT).as_posix(),
              "limits": ["Soli dati sintetici per gli aggiornamenti; CPU e ripresa a fine epoca.",
                         "Il pacchetto completo di Emilio e i controlli reali del giorno 4 restano necessari."]}
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
