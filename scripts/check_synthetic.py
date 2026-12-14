"""Verifica batch sintetico, modello e loss del giorno 1 senza aggiornare i pesi."""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

# Impostazione richiesta da cuBLAS per il determinismo CUDA, prima dell'import di torch.
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import torch
from torch.utils.data import DataLoader

from seaclear.model import MobileNetUNet, segmentation_loss
from seaclear.synthetic import SyntheticDataset, make_fixture


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check_loss(weight, smooth, device):
    target = torch.tensor([[[1, 0, 1]]], dtype=torch.long, device=device)
    valid = torch.tensor([[[True, True, False]]], device=device)
    logits = torch.zeros(1, 2, 1, 3, requires_grad=True, device=device)
    loss = segmentation_loss(logits, target, valid, dice_weight=weight, smooth=smooth)

    # Caso calcolabile a mano: due pixel validi, probabilità uniformi e un pixel rifiuto.
    expected_ce = math.log(2)
    expected_dice = 1 - (1 + smooth) / (2 + smooth)
    require(abs(loss["ce"].item() - expected_ce) < 1e-6, "Manual CE mismatch.")
    require(abs(loss["dice"].item() - expected_dice) < 1e-6, "Manual Dice mismatch.")
    require(abs(loss["total"].item() - (expected_ce + weight * expected_dice)) < 1e-6,
            "Manual combined loss mismatch.")
    loss["total"].backward()
    require(torch.count_nonzero(logits.grad[:, :, :, 2:]).item() == 0,
            "Ignored pixel has nonzero gradient.")
    require(logits.grad[:, :, :, :2].abs().sum().item() > 0, "Valid gradient is zero.")
    changed = logits.detach().clone()
    changed[:, 0, :, 2] = 100
    changed[:, 1, :, 2] = -100
    changed_target = target.clone()
    changed_target[:, :, 2] = 0
    altered = segmentation_loss(changed, changed_target, valid, dice_weight=weight, smooth=smooth)
    require(torch.equal(loss["total"].detach(), altered["total"]),
            "Changing ignored logits/targets changed the loss.")
    empty = segmentation_loss(torch.zeros_like(logits), torch.zeros_like(target), valid,
                              dice_weight=weight, smooth=smooth)
    require(torch.isfinite(empty["total"]).item(), "Empty foreground loss is not finite.")
    try:
        segmentation_loss(logits, target, torch.zeros_like(valid))
    except ValueError as exc:
        require("no valid pixels" in str(exc), "Unexpected rejection reason.")
    else:
        raise AssertionError("Fully ignored batch was not rejected.")
    return {"manual_ce": loss["ce"].item(), "manual_dice_loss": loss["dice"].item(),
            "empty_foreground_loss": empty["total"].item(),
            "ignored_loss_invariant": True, "ignored_gradient_zero": True,
            "all_ignored_rejected": True}


def run(config):
    require(config["device"] in {"cpu", "cuda"}, "Expected device cpu or cuda.")
    device = torch.device(config["device"])
    if device.type == "cuda":
        require(torch.cuda.is_available(), "CUDA requested but unavailable; no silent CPU fallback.")
        torch.cuda.manual_seed_all(config["seed"])
        torch.cuda.reset_peak_memory_stats(device)

    def synchronize():
        if device.type == "cuda":
            torch.cuda.synchronize(device)
    require(config["model"] == "unet_mobilenet_v3_small", "Unknown candidate model.")
    require(config["encoder_weights"] is None, "Day-1 check uses random weights only.")
    require(config["batch_size"] == 3, "Fixture check expects all three examples in one batch.")
    random.seed(config["seed"])
    np.random.seed(config["seed"])
    torch.manual_seed(config["seed"])
    torch.set_num_threads(config["torch_threads"])
    warn_only = config.get("deterministic_warn_only", False)
    require(isinstance(warn_only, bool), "deterministic_warn_only must be boolean.")
    torch.use_deterministic_algorithms(True, warn_only=warn_only)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    artifact_root = (ROOT / config["artifact_root"]).resolve()
    require(artifact_root.is_relative_to((ROOT / "outputs").resolve()),
            "Synthetic artifacts must remain inside outputs/.")
    
    # Prima generiamo e rileggiamo il pacchetto: la prova include anche il formato su disco.
    start = perf_counter()
    manifest = make_fixture(artifact_root, config["seed"])
    dataset = SyntheticDataset(manifest, size=config["input_size"],
                               mean=config["mean"], std=config["std"])
    batch = next(iter(DataLoader(dataset, batch_size=config["batch_size"],
                                 shuffle=False, num_workers=0)))
    loading_seconds = perf_counter() - start
    size = config["input_size"]
    require(list(batch["image"].shape) == [3, 3, size, size], "Incorrect RGB batch shape.")
    require(list(batch["target"].shape) == [3, size, size], "Incorrect target shape.")
    require(torch.isfinite(batch["image"]).all().item(), "Nonfinite normalized RGB.")
    require(batch["target"][1].sum().item() == 0, "Expected one empty target.")
    require((batch["target"][2].bool() & ~batch["valid"][2]).any().item(),
            "Ignored region must also cover foreground.")
    for index in range(len(dataset)):
        left, top, right, bottom = batch["padding_ltrb"][index].tolist()
        support = torch.zeros(size, size, dtype=torch.bool)
        support[top:size - bottom, left:size - right] = True
        require(not batch["valid"][index][~support].any().item(), "Padding is marked valid.")
        require(not batch["target"][index][~support].any().item(), "Target leaked into padding.")

    # Il modello e i tensori devono essere sullo stesso dispositivo effettivo.
    start = perf_counter()
    model = MobileNetUNet(weights=None, freeze_encoder=config["freeze_encoder"]).to(device)
    image = batch["image"].to(device)
    target = batch["target"].to(device)
    valid = batch["valid"].to(device)
    model.train()
    encoder_buffers = {name: buffer.clone() for name, buffer in model.encoder.named_buffers()}
    synchronize()
    build_seconds = perf_counter() - start
    start = perf_counter()
    logits = model(image)
    synchronize()
    forward_seconds = perf_counter() - start
    require(list(logits.shape) == [3, 2, size, size], "Incorrect output shape.")
    require(torch.isfinite(logits).all().item(), "Nonfinite logits.")
    probability = logits.detach().softmax(dim=1)[:, 1]
    require(torch.isfinite(probability).all().item(), "Nonfinite probabilities.")
    require(((probability >= 0) & (probability <= 1)).all().item(), "Probability outside [0,1].")
    logits.retain_grad()
    synchronize()
    start = perf_counter()
    loss = segmentation_loss(logits, target, valid,
                             dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
    require(all(torch.isfinite(value).item() for value in loss.values()), "Nonfinite loss.")
    
    # Il backward verifica i gradienti; senza optimizer.step() i pesi non cambiano.
    loss["total"].backward()
    synchronize()
    backward_seconds = perf_counter() - start
    grads = [p.grad for p in model.parameters() if p.requires_grad]
    require(all(g is not None and torch.isfinite(g).all().item() for g in grads),
            "Missing or nonfinite decoder gradients.")
    require(any(g.abs().sum().item() > 0 for g in grads), "No nonzero decoder gradients.")
    ignored = (~valid)[:, None].expand_as(logits)
    require(logits.grad[ignored].count_nonzero().item() == 0, "Ignored output gradient is nonzero.")
    if config["freeze_encoder"]:
        require(all(p.grad is None for p in model.encoder.parameters()), "Encoder received gradients.")
        require(all(torch.equal(buffer, encoder_buffers[name])
                    for name, buffer in model.encoder.named_buffers()), "Encoder BatchNorm changed.")
    loss_checks = check_loss(config["dice_weight"], config["dice_smooth"], device)
    sources = [ROOT / "scripts/check_synthetic.py", ROOT / "src/seaclear/__init__.py",
               ROOT / "src/seaclear/model.py", ROOT / "src/seaclear/synthetic.py"]
    return {
        "device": str(device), "input_device": str(image.device),
        "logits_device": str(logits.device),
        "model_device": str(next(model.parameters()).device),
        "cuda": ({"name": torch.cuda.get_device_name(device),
                  "total_memory_bytes": torch.cuda.get_device_properties(device).total_memory,
                  "peak_allocated_bytes": torch.cuda.max_memory_allocated(device),
                  "torch_cuda_version": torch.version.cuda} if device.type == "cuda" else None),
        "determinism": {"algorithms": True, "warn_only": warn_only,
                        "cublas_workspace_config": os.environ["CUBLAS_WORKSPACE_CONFIG"],
                        "cudnn_benchmark": False, "tf32": False},
        "manifest": manifest.relative_to(ROOT).as_posix(), "manifest_sha256": sha256(manifest),
        "fixture_files_sha256": {p.relative_to(ROOT).as_posix(): sha256(p)
                                 for p in sorted((artifact_root / "data").glob("*.png"))},
        "source_sha256": {p.relative_to(ROOT).as_posix(): sha256(p) for p in sources},
        "sample_ids": batch["sample_id"], "image_shape": list(batch["image"].shape),
        "target_shape": list(batch["target"].shape), "logits_shape": list(logits.shape),
        "probability_shape": list(probability.shape),
        "geometry": [{"sample_id": sample_id,
                      **{key: batch[key][i].tolist()
                         for key in ("original_hw", "resized_hw", "padding_ltrb")},
                      "valid_pixels": batch["valid"][i].sum().item()}
                     for i, sample_id in enumerate(batch["sample_id"])],
        "probability_range": [probability.min().item(), probability.max().item()],
        "loss": {name: value.item() for name, value in loss.items()},
        "loss_checks": loss_checks, "decoder_gradients_finite_nonzero": True,
        "encoder_frozen": config["freeze_encoder"], "padding_excluded": True,
        "parameters": sum(p.numel() for p in model.parameters()),
        "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "timings_seconds": {"fixture_and_load": loading_seconds, "build_model": build_seconds,
                            "forward_single_batch_no_warmup": forward_seconds,
                            "loss_and_backward": backward_seconds},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/smoke_synthetic.json"))
    parser.add_argument("--report", type=Path,
                        default=Path("outputs/verifiche/batch-sintetico.json"))
    parser.add_argument("--responsible", default="Daniel Spedicato")
    args = parser.parse_args()
    config_path = ROOT / args.config
    config = json.loads(config_path.read_text(encoding="utf-8"))
    report = {
        "status": "RUNNING", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "responsible": args.responsible, "kind": "synthetic_technical_check",
        "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "working_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"],
                                                          cwd=ROOT, text=True).strip()),
        "config": config, "config_sha256": sha256(config_path),
        "python": platform.python_version(), "platform": platform.platform(),
        "executable": sys.executable, "cpu": platform.processor(),
        "device_requested": config["device"], "device": None,
        "versions": {p: metadata.version(p) for p in ("torch", "torchvision", "numpy", "Pillow")},
        "initial_weights": {"source": "random initialization from recorded seed",
                            "pretrained": False, "weights_license": "not applicable: no weights downloaded"},
        "optimizer_updates": 0, "network_training_budget_consumed": 0,
        "limits": ["No real samples or P12 performance measurement. Runtime context is recorded separately.",
                   "Candidate architecture and loss; final day-3 choices remain open.",
                   "Single batch timings without warmup are not training throughput estimates."],
    }
    try:
        report.update(run(config))
        report["status"] = "PASSED"
    except Exception as exc:
        report["status"] = "FAILED"
        report["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        output = ROOT / args.report
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{report['status']}: {output}")
    print(json.dumps({key: report[key] for key in ("logits_shape", "loss", "loss_checks")}, indent=2))


if __name__ == "__main__":
    main()
