"""Misura su CPU il candidato preaddestrato senza addestrarlo sui dati reali.

I passi Adam usano soltanto la fixture sintetica. I dati del pilota servono
alla misura di caricamento e inferenza; non guidano scelte di soglia o pesi.
"""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from time import perf_counter
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch
from torch.utils.data import DataLoader
from torchvision.models import MobileNet_V3_Small_Weights

from run_pilot import process_memory
from seaclear.data import PilotDataset
from seaclear.model import MobileNetUNet, segmentation_loss
from seaclear.synthetic import SyntheticDataset, make_fixture
from seaclear.train import save_checkpoint, seed_everything


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/baseline_ab_cpu.json"))
    parser.add_argument("--output", type=Path, default=Path("outputs/day3-candidate-cpu"))
    args = parser.parse_args()
    config = json.loads((ROOT / args.config).read_text(encoding="utf-8"))
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    if config["device"] != "cpu" or config["size"] != 256 or config["batch_size"] != 2:
        raise ValueError("Questo profilo verifica il recupero CPU a 256 px e batch 2.")
    if sha256(ROOT / config["development_manifest"]) != config["development_manifest_sha256"]:
        raise ValueError("Manifest di sviluppo diverso dalla selezione ricevuta.")
    output.mkdir(parents=True)
    seed_everything(config["seed"], config["torch_threads"])
    weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
    begin = perf_counter()
    weights.get_state_dict(progress=True, check_hash=True)
    source_path = Path(torch.hub.get_dir()) / "checkpoints" / Path(urlparse(weights.url).path).name
    source_digest = sha256(source_path)
    if not source_digest.startswith("047dcff4"):
        raise ValueError("Hash dei pesi diverso dal rilascio torchvision.")
    weights_seconds = perf_counter() - begin
    # Il seed precede la costruzione: encoder preaddestrato e decoder casuale ripetibile.
    model = MobileNetUNet(weights=weights, freeze_encoder=True)
    initial = {k: v.detach().clone() for k, v in model.state_dict().items()}
    torch.save({"model_state": initial, "seed": config["seed"], "model": config["model"],
                "encoder_weights": config["encoder_weights"]}, output / "initialization.pt")
    initialization = {
        "description": "Stato iniziale comune A/B, prima di ogni aggiornamento: stesso encoder ImageNet e stesso decoder da seed 42.",
        "checkpoint": (output / "initialization.pt").relative_to(ROOT).as_posix(),
        "checkpoint_sha256": sha256(output / "initialization.pt"),
        "weights_enum": config["encoder_weights"], "weights_url": weights.url,
        "weights_file_sha256": source_digest, "weights_bytes": source_path.stat().st_size,
        "weights_cache_path": str(source_path), "seed": config["seed"],
        "code_license": "torchvision: BSD-3-Clause; vedere la licenza del progetto sorgente",
        "weights_terms_source": "https://docs.pytorch.org/vision/stable/models.html",
        "weights_terms_note": "I pesi derivano da ImageNet-1K; conservare fonte e condizioni dei dati di origine, distinte dalla licenza del codice.",
    }
    (output / "initialization.json").write_text(json.dumps(initialization, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    manifest = make_fixture(output / "fixture", config["seed"])
    synthetic = SyntheticDataset(manifest, size=config["size"], mean=config["mean"], std=config["std"])
    loader = DataLoader(synthetic, batch_size=config["batch_size"], shuffle=False, drop_last=True, num_workers=0)
    batch = next(iter(loader))
    optimizer = torch.optim.Adam((p for p in model.parameters() if p.requires_grad), lr=config["learning_rate"])
    timings, losses = [], []
    model.train()
    for index in range(8):
        begin = perf_counter()
        optimizer.zero_grad(set_to_none=True)
        loss = segmentation_loss(model(batch["image"]), batch["target"], batch["valid"],
                                 dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
        loss["total"].backward()
        if not torch.isfinite(loss["total"]) or not all(
                p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters()):
            raise ValueError("Loss o gradiente non finito.")
        optimizer.step()
        elapsed = perf_counter() - begin
        losses.append(loss["total"].item())
        if index >= 2:
            timings.append(elapsed)
    if not all(torch.equal(v, initial[k]) for k, v in model.state_dict().items() if k.startswith("encoder.")):
        raise ValueError("Encoder o BatchNorm modificati nonostante il congelamento.")
    if all(torch.equal(v, initial[k]) for k, v in model.state_dict().items()):
        raise ValueError("I passi Adam sintetici non hanno modificato il decoder.")
    generator = torch.Generator().manual_seed(config["seed"])
    save_times = []
    for _ in range(3):
        begin = perf_counter()
        save_checkpoint(output / "synthetic_profile.pt", model, optimizer, config,
                        sha256(manifest), 8, 0, generator)
        save_times.append(perf_counter() - begin)
    restored = torch.load(output / "synthetic_profile.pt", map_location="cpu", weights_only=True)
    if not all(torch.equal(v, restored["model_state"][k]) for k, v in model.state_dict().items()):
        raise ValueError("Checkpoint sintetico non riletto correttamente.")

    # Ripristiniamo l'inizializzazione prima di misurare l'inferenza reale.
    model.load_state_dict(initial)
    model.eval()
    data_root = ROOT / "outputs/pilota-ricevuto"
    loads, inference = [], []
    real_loader = DataLoader(PilotDataset(data_root / "manifest.csv", split="train", size=config["size"],
                                         mean=config["mean"], std=config["std"]), batch_size=2, num_workers=0)
    iterator = iter(real_loader)
    for _ in range(len(real_loader)):
        begin = perf_counter()
        next(iterator)
        loads.append(perf_counter() - begin)
    val_loader = DataLoader(PilotDataset(data_root / "manifest.csv", split="val", size=config["size"],
                                        mean=config["mean"], std=config["std"]), batch_size=2, num_workers=0)
    begin = perf_counter()
    with torch.inference_mode():
        for real in val_loader:
            start = perf_counter()
            prediction = model(real["image"]).softmax(1)[:, 1]
            if not torch.isfinite(prediction).all():
                raise ValueError("Output reale non finito.")
            inference.append(perf_counter() - start)
    validation_seconds = perf_counter() - begin
    compute = statistics.mean(timings)
    load = statistics.mean(loads)
    save = statistics.mean(save_times)
    per_epoch = config["expected_updates_per_epoch"] * (compute + load) + validation_seconds * 50 / 8 + 2 * save
    sources = ("scripts/profile_candidate.py", "src/seaclear/model.py", "src/seaclear/train.py",
               args.config.as_posix())
    report = {
        "status": "PASSED", "responsible": "Daniel Spedicato", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "source_sha256": {name: sha256(ROOT / name) for name in sources},
        "config": config, "device": "cpu", "cpu": platform.processor(), "python": platform.python_version(),
        "versions": {p: version(p) for p in ("torch", "torchvision", "numpy", "Pillow", "pycocotools")},
        "initialization": initialization, "weights_download_and_read_seconds": weights_seconds,
        "parameters": {"total": sum(p.numel() for p in model.parameters()),
                       "trainable": sum(p.numel() for p in model.parameters() if p.requires_grad)},
        "synthetic_profile": {"warmup_batches": 2, "measured_batches": 6, "optimizer_updates": 8,
                              "batch_seconds": timings, "mean_forward_loss_backward_adam_seconds": compute,
                              "losses": losses, "encoder_unchanged": True, "decoder_changed": True},
        "pilot_loading": {"batches": len(loads), "batch_seconds": loads, "mean_seconds": load},
        "pilot_validation": {"samples": 8, "forward_seconds": inference,
                             "loading_and_forward_seconds": validation_seconds,
                             "includes_metrics_or_export": False},
        "checkpoint": {"save_seconds": save_times, "mean_seconds": save,
                       "bytes": (output / "synthetic_profile.pt").stat().st_size, "reload_verified": True},
        "memory": process_memory(),
        "rough_raw_estimate": {"seconds_per_epoch": per_epoch,
                               "seconds_for_20_epochs": config["epochs"] * per_epoch,
                               "seconds_for_two_runs_before_enhancement_and_metrics": 2 * config["epochs"] * per_epoch,
                               "safety_factor_for_planning": 3,
                               "provisional_planning_seconds_two_runs": 6 * config["epochs"] * per_epoch},
        "real_optimizer_updates": 0, "network_training_budget_consumed": 0,
        "limits": ["I passi Adam sono sintetici; le immagini reali servono solo a caricamento e inferenza.",
                   "Stima orientativa: validation su 8 campioni scalata a 50, senza metriche originali o esportazione.",
                   "Costo White Balance e CLAHE ancora da misurare; non e una stima completa di B.",
                   "Confermare sul pacchetto di sviluppo prima delle corse A/B; disponibilita oraria da concordare."],
    }
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
