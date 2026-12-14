"""Misura il pilota reale senza aggiornare pesi o consumare una nuova corsa.

Il backward verifica il carico di calcolo; Adam.step non viene eseguito.
I tempi non rappresentano un addestramento completo né una prova di ripresa.
"""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import statistics
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch
from torch.utils.data import DataLoader

from check_pilot import run as check_package
from seaclear.data import PilotDataset
from seaclear.model import MobileNetUNet, segmentation_loss
from seaclear.predict import export_probabilities


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Serve una cartella nuova dentro outputs/.")
    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("GPU non assegnata: attivare il runtime GPU. Nessun fallback CPU.")
    checkpoint = (ROOT / args.checkpoint).resolve()
    if sha256(checkpoint) != "0e5eaae6c000b2ecd2aafb98a65370760c09dccf2b19228353db94dae83ac59a":
        raise ValueError("Checkpoint diverso dal pilota verificato.")
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    config = state["config"]
    root = ROOT / config["data_root"]
    if sha256(root / "manifest.csv") != state["manifest_sha256"]:
        raise ValueError("Manifest diverso da quello del checkpoint.")
    if sha256(ROOT / config["input_archive"]) != config["input_archive_sha256"]:
        raise ValueError("Archivio originale diverso dalla consegna.")
    package = check_package(root)
    device = torch.device(args.device)
    torch.manual_seed(config["seed"])
    torch.set_num_threads(config["torch_threads"])
    torch.use_deterministic_algorithms(True, warn_only=device.type == "cuda")
    torch.backends.cudnn.benchmark = False
    output.mkdir(parents=True)
    report = {
        "status": "STARTED", "kind": "real_pilot_profile_without_updates",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "responsible": "Daniel Spedicato", "device": str(device),
        "python": platform.python_version(), "platform": platform.platform(),
        "versions": {p: version(p) for p in ("torch", "torchvision", "numpy", "Pillow", "pycocotools")},
        "checkpoint_config": config,
        "profile_config": {"device": str(device), "batch_size": config["batch_size"],
                           "size": config["size"], "seed": config["seed"],
                           "warmup_batches": 2, "measured_batches": 6,
                           "precision": "float32", "optimizer_step": False},
        "manifest_sha256": state["manifest_sha256"],
        "checkpoint_sha256": sha256(checkpoint), "package_check": package,
        "optimizer_updates": 0, "network_training_budget_consumed": 0,
        "limits": ["Forward, loss e backward senza Adam.step: nessun addestramento GPU.",
                   "Tempi del pilota 256 px, batch 2: nessuna estrapolazione a 512 px.",
                   "Nessuna prova di ripresa dell'ottimizzatore; prevista al giorno 3."],
    }

    def sync():
        if device.type == "cuda":
            torch.cuda.synchronize()

    try:
        train_data = PilotDataset(root / "manifest.csv", split="train", size=config["size"],
                                  mean=config["mean"], std=config["std"])
        val_data = PilotDataset(root / "manifest.csv", split="val", size=config["size"],
                                mean=config["mean"], std=config["std"])
        loader = DataLoader(train_data, batch_size=config["batch_size"], shuffle=False, num_workers=0)
        model = MobileNetUNet(weights=None, freeze_encoder=config["freeze_encoder"])
        model.load_state_dict(state["model_state"])
        model.to(device).train()
        if device.type == "cuda":
            properties = torch.cuda.get_device_properties(device)
            report["gpu"] = {"name": properties.name, "total_memory_bytes": properties.total_memory,
                             "torch_cuda_version": torch.version.cuda}
            torch.cuda.reset_peak_memory_stats()

        # Due batch iniziali riscaldano i kernel. Misuriamo poi tutti i sei batch.
        records = []
        for phase in ("warmup", "measured"):
            iterator = iter(loader)
            for index in range(2 if phase == "warmup" else len(loader)):
                begin = perf_counter()
                batch = next(iterator)
                loading = perf_counter() - begin
                if not batch["valid"].any():
                    raise ValueError("Batch privo di pixel validi: profilo interrotto senza aggiornamenti.")
                model.zero_grad(set_to_none=True)
                sync()
                begin = perf_counter()
                image, target, valid = (batch[k].to(device) for k in ("image", "target", "valid"))
                sync()
                transfer = perf_counter() - begin
                begin = perf_counter()
                logits = model(image)
                loss = segmentation_loss(logits, target, valid,
                                         dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
                if not torch.isfinite(loss["total"]):
                    raise ValueError("Loss non finita.")
                loss["total"].backward()
                sync()
                elapsed = perf_counter() - begin
                if not all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters()):
                    raise ValueError("Gradiente non finito.")
                if logits.device.type != device.type:
                    raise ValueError("Output sul dispositivo errato.")
                records.append({"phase": phase, "batch": index + 1, "sample_ids": batch["sample_id"],
                                "load_seconds": loading, "transfer_seconds": transfer,
                                "forward_loss_backward_seconds": elapsed,
                                "loss": float(loss["total"].detach()), "logits_device": str(logits.device)})
        model.zero_grad(set_to_none=True)
        # Confrontiamo anche i buffer: BatchNorm dell'encoder deve restare congelata.
        if not all(torch.equal(value.cpu(), state["model_state"][name])
                   for name, value in model.state_dict().items()):
            raise ValueError("Pesi o buffer modificati durante il profilo.")
        report["weights_and_buffers_unchanged"] = True
        report["batches"] = records
        report["mean_measured_forward_loss_backward_seconds"] = statistics.mean(
            r["forward_loss_backward_seconds"] for r in records if r["phase"] == "measured")

        # Il lettore resta CPU; il piccolo adattatore trasferisce le sole immagini.
        class DeviceLoader:
            def __iter__(self):
                for batch in DataLoader(val_data, batch_size=config["batch_size"], num_workers=0):
                    batch["image"] = batch["image"].to(device)
                    yield batch

        report["validation_export"] = export_probabilities(model, DeviceLoader(), output,
                                                          config["size"], config["threshold"])
        sync()
        begin = perf_counter()
        torch.save(state, output / "checkpoint_copy.pt")
        report["checkpoint_save_seconds"] = perf_counter() - begin
        restored = torch.load(output / "checkpoint_copy.pt", map_location="cpu", weights_only=True)
        if not all(torch.equal(v, restored["model_state"][k]) for k, v in state["model_state"].items()):
            raise ValueError("Rilettura del checkpoint fallita.")
        report["checkpoint_copy_verified"] = True
        if device.type == "cuda":
            report["gpu"].update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                                  peak_reserved_bytes=torch.cuda.max_memory_reserved())
        report["status"] = "PASSED"
    except Exception as exc:
        report["status"] = "FAILED"
        report["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
