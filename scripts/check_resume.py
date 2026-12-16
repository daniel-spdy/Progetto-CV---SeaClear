"""Confronta training continuo e ripreso in processi nuovi su dati sintetici.

La fixture esercita anche gli stati casuali Python, NumPy e Torch. Il confronto
esatto comprende pesi, Adam, ordine dei batch, loss e stati casuali finali.
"""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import torch
from torch.utils.data import DataLoader

from seaclear.model import MobileNetUNet
from seaclear.synthetic import SyntheticDataset, make_fixture
from seaclear.train import restore_checkpoint, seed_everything, train_epochs


class RandomizedSyntheticDataset(SyntheticDataset):
    """Perturba la sola immagine sintetica per verificare i tre generatori casuali."""

    def __getitem__(self, index):
        batch = super().__getitem__(index)
        noise = (random.random() + float(np.random.random()) + torch.rand(()).item()) * 0.001
        batch["image"] = batch["image"] + noise
        return batch


def equal(left, right):
    if isinstance(left, torch.Tensor):
        return torch.equal(left, right)
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(equal(left[k], right[k]) for k in left)
    if isinstance(left, (list, tuple)):
        return len(left) == len(right) and all(equal(a, b) for a, b in zip(left, right))
    return left == right


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/check_resume_day3.json"))
    parser.add_argument("--output", type=Path, default=Path("outputs/day3-resume-synthetic"))
    parser.add_argument("--worker", choices=("continuous", "partial", "resumed"))
    args = parser.parse_args()
    config = json.loads((ROOT / args.config).read_text(encoding="utf-8"))
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("La prova deve scrivere dentro outputs/.")
    if args.worker:
        seed_everything(config["seed"], config["torch_threads"])
        manifest = output / "fixture/manifest.csv"
        dataset = RandomizedSyntheticDataset(manifest, size=config["size"],
                                             mean=config["mean"], std=config["std"])
        generator = torch.Generator().manual_seed(config["seed"])
        loader = DataLoader(dataset, batch_size=config["batch_size"], shuffle=True,
                            generator=generator, num_workers=0)
        model = MobileNetUNet(weights=None, freeze_encoder=True)
        branch = output / ("continuous" if args.worker == "continuous" else "interrupted")
        branch.mkdir(exist_ok=True)
        result = train_epochs(model, loader, config, branch,
                              hashlib.sha256(manifest.read_bytes()).hexdigest(), generator,
                              resume=branch / "checkpoint_last.pt" if args.worker == "resumed" else None,
                              stop_after_epoch=1 if args.worker == "partial" else None)
        print(json.dumps(result))
        return
    output.mkdir(parents=True, exist_ok=False)
    make_fixture(output / "fixture", config["seed"])
    for mode in ("continuous", "partial", "resumed"):
        command = [sys.executable, str(Path(__file__).resolve()), "--config", str(args.config),
                   "--output", str(output), "--worker", mode]
        process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        (output / (mode + ".log")).write_text(process.stdout + process.stderr, encoding="utf-8")
        if process.returncode:
            raise RuntimeError("Verifica fallita: consultare " + mode + ".log")
    left = torch.load(output / "continuous/checkpoint_last.pt", map_location="cpu", weights_only=True)
    right = torch.load(output / "interrupted/checkpoint_last.pt", map_location="cpu", weights_only=True)
    checks = {name: equal(left[name], right[name]) for name in left}
    if not all(checks.values()):
        raise AssertionError("Stato ripreso diverso dal continuo: " + str(checks))

    model = MobileNetUNet(weights=None, freeze_encoder=True)
    optimizer = torch.optim.Adam((p for p in model.parameters() if p.requires_grad), lr=config["learning_rate"])
    generator = torch.Generator()
    negatives = {}
    for kind, changed_config, changed_manifest in (
            ("config", dict(config, learning_rate=0.01), left["manifest_sha256"]),
            ("manifest", config, "0" * 64)):
        try:
            restore_checkpoint(output / "continuous/checkpoint_last.pt", model, optimizer,
                               changed_config, changed_manifest, generator)
        except ValueError:
            negatives[kind] = True
        else:
            raise AssertionError("Ripresa incoerente accettata: " + kind)
    intermediate = dict(left, completed_epochs=0)
    torch.save(intermediate, output / "intermediate-rejected.pt")
    try:
        restore_checkpoint(output / "intermediate-rejected.pt", model, optimizer, config,
                           left["manifest_sha256"], generator)
    except ValueError:
        negatives["incomplete_epoch"] = True
    else:
        raise AssertionError("Checkpoint senza epoca completata accettato.")
    sources = ("src/seaclear/train.py", "scripts/check_resume.py", "configs/check_resume_day3.json")
    report = {
        "status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "responsible": "Daniel Spedicato", "kind": "synthetic_resume_in_new_processes",
        "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sources},
        "config": config, "manifest_sha256": left["manifest_sha256"],
        "versions": {p: version(p) for p in ("torch", "torchvision", "numpy", "Pillow")},
        "device": "cpu", "completed_epochs": left["completed_epochs"], "updates": left["updates"],
        "exact_state_equality": checks, "invalid_resume_rejected": negatives,
        "worker_processes": 3, "real_images_used": 0, "network_training_budget_consumed": 0,
        "limits": ["Ripresa verificata su CPU a fine epoca, num_workers=0.",
                   "CUDA, cambio dispositivo e ripresa a meta epoca non attestati."],
        "artifacts": output.relative_to(ROOT).as_posix(),
    }
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
