"""Consegna di Daniel del giorno 2: pilota RAW e inferenza ripetibile dal checkpoint.

La modalità predefinita esegue una sola corsa reale, con cartella nuova. Passando
--checkpoint si esegue soltanto l'inferenza, senza consumare un altro addestramento.
"""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from time import perf_counter
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch
from torch.utils.data import DataLoader

from check_pilot import run as check_package
from seaclear.data import PilotDataset
from seaclear.model import MobileNetUNet, segmentation_loss
from seaclear.predict import export_probabilities
from seaclear.train import seed_everything, train_pilot


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def process_memory():
    """Registra il picco di memoria del processo, non la sola memoria dei tensori."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                    "PagefileUsage", "PeakPagefileUsage")]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return {"peak_working_set_bytes": counters.PeakWorkingSetSize,
                "scope": "processo Python completo, inclusi runtime e librerie"}
    import resource
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {"peak_working_set_bytes": int(peak if sys.platform == "darwin" else peak * 1024),
            "scope": "processo Python completo, inclusi runtime e librerie"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/pilot_train_day2.json"))
    parser.add_argument("--checkpoint", type=Path, help="Esegue solo inferenza dai pesi indicati.")
    parser.add_argument("--output", type=Path, help="Nuova cartella, solo per la modalità inferenza.")
    args = parser.parse_args()
    if args.checkpoint:
        if args.output is None:
            raise ValueError("Per ripetere l'inferenza indicare --output con una cartella nuova.")
        checkpoint_input = (ROOT / args.checkpoint).resolve()
        state = torch.load(checkpoint_input, map_location="cpu", weights_only=True)
        config = state["config"]
        output = (ROOT / args.output).resolve()
    else:
        if args.output is not None:
            raise ValueError("Il training usa la cartella fissata nella configurazione, senza copie accidentali.")
        config = json.loads((ROOT / args.config).read_text(encoding="utf-8"))
        output = (ROOT / config["output"]).resolve()
    if not output.is_relative_to((ROOT / "outputs").resolve()) or output.exists():
        raise ValueError("Serve una cartella nuova dentro outputs/. Non sovrascrivere una corsa esistente.")
    if config["device"] != "cpu" or config["encoder_weights"] is not None:
        raise ValueError("Il pilota tecnico corrente usa CPU e inizializzazione casuale dichiarata.")
    if config["epochs"] != 1 or not 1 <= config["max_updates"] <= 6:
        raise ValueError("Questo incremento autorizza una sola epoca e al massimo sei aggiornamenti.")

    root = (ROOT / config["data_root"]).resolve()
    # Verifichiamo che la corsa usi l'archivio originale ricevuto da Emilio.
    if sha256(ROOT / config["input_archive"]) != config["input_archive_sha256"]:
        raise ValueError("Lo ZIP di partenza non coincide con l'originale di Emilio.")
    manifest_hash = sha256(root / "manifest.csv")
    if manifest_hash != config["expected_manifest_sha256"]:
        raise ValueError("Manifest diverso da quello fissato per la consegna di Emilio.")
    if args.checkpoint and manifest_hash != state["manifest_sha256"]:
        raise ValueError("Il checkpoint appartiene a un altro manifest.")
    package_check = check_package(root)
    seed_everything(config["seed"], config["torch_threads"])
    output.mkdir(parents=True)
    snapshot = output / "code"
    sources = list((ROOT / "src/seaclear").glob("*.py")) + [
        ROOT / p for p in ("scripts/run_pilot.py", "scripts/check_pilot.py", "scripts/evaluate_pilot.py",
                          "configs/pilot_train_day2.json", "configs/pilot_day2.json",
                          "requirements-cpu.txt", "requirements-data.txt", "requirements-colab.txt")]
    hashes = {}
    for source in sources:
        relative = source.relative_to(ROOT)
        destination = snapshot / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        hashes[relative.as_posix()] = sha256(source)

    report = {
        "run_id": config["run_id"], "responsible": "Daniel Spedicato",
        "kind": "checkpoint_inference" if args.checkpoint else "real_data_technical_pilot",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(), "status": "STARTED",
        "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "working_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()),
        "source_sha256": hashes, "config": config, "manifest_sha256": manifest_hash,
        "input_archive_sha256": config["input_archive_sha256"],
        "training_budget_ordinal": config["training_budget_ordinal"],
        "versions": {p: version(p) for p in ("pip", "numpy", "Pillow", "torch", "torchvision", "pycocotools")},
        "python": platform.python_version(), "platform": platform.platform(), "cpu": platform.processor(),
        "device": "cpu", "validity_policy": "annotated_only_exclude_cross_group_overlap_v1",
        "initialization": {"pretrained": False, "source": "inizializzazione casuale da seed 42",
                           "weights_license": "non applicabile: nessun peso scaricato"},
        "optimizer_updates_this_invocation": 0, "network_training_budget_consumed": 0,
        "limits": ["Pilota tecnico sui soli pixel annotati non ambigui; non è il confronto P12 finale.",
                   "Nessuna selezione di checkpoint, epoche o soglia usando Slano.",
                   "I tempi del piccolo lotto non sono una stima delle corse complete CPU/GPU."],
    }
    save_json(output / "report.json", report)
    save_json(output / "effective_config.json", config)
    save_json(output / "package_check.json", package_check)
    begin = perf_counter()
    try:
        train_data = PilotDataset(root / "manifest.csv", split="train", size=config["size"],
                                  mean=config["mean"], std=config["std"])
        val_data = PilotDataset(root / "manifest.csv", split="val", size=config["size"],
                                mean=config["mean"], std=config["std"])
        generator = torch.Generator().manual_seed(config["seed"])
        train_loader = DataLoader(train_data, batch_size=config["batch_size"], shuffle=True,
                                  generator=generator, num_workers=0)
        val_loader = DataLoader(val_data, batch_size=config["batch_size"], shuffle=False, num_workers=0)
        model = MobileNetUNet(weights=None, freeze_encoder=config["freeze_encoder"])
        if args.checkpoint:
            model.load_state_dict(state["model_state"])
            checkpoint = checkpoint_input
            report["checkpoint_training_updates"] = state["updates"]
        else:
            # Questo passaggio verifica il contratto sul batch reale prima di usare l'ottimizzatore.
            sample = next(iter(DataLoader(train_data, batch_size=2, shuffle=False, num_workers=0)))
            with torch.no_grad():
                probe = model(sample["image"])
                probe_loss = segmentation_loss(probe, sample["target"], sample["valid"],
                                                dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
            report["real_batch_check"] = {
                "image_shape": list(sample["image"].shape), "logits_shape": list(probe.shape),
                "target_dtype": str(sample["target"].dtype), "valid_dtype": str(sample["valid"].dtype),
                "loss": {name: value.item() for name, value in probe_loss.items()},
            }
            result = train_pilot(model, train_loader, config, output, manifest_hash, generator)
            report["training"] = result
            report["optimizer_updates_this_invocation"] = result["updates"]
            report["network_training_budget_consumed"] = int(result["updates"] > 0)
            checkpoint = Path(result["checkpoint"])
        report["checkpoint"] = str(checkpoint)
        report["checkpoint_sha256"] = sha256(checkpoint)
        report["validation_export"] = export_probabilities(model, val_loader, output,
                                                          config["size"], config["threshold"])
        report["counts"] = {"train": len(train_data), "val": len(val_data)}
        report["memory"] = process_memory()
        report["total_seconds"] = perf_counter() - begin
        report["status"] = "PASSED"
    except Exception:
        report["status"] = "FAILED"
        report["error"] = traceback.format_exc()
        checkpoint = output / "checkpoint_last.pt"
        if checkpoint.is_file():
            progress = torch.load(checkpoint, map_location="cpu", weights_only=True)
            report["optimizer_updates_this_invocation"] = progress["updates"]
            report["network_training_budget_consumed"] = int(progress["updates"] > 0)
        raise
    finally:
        save_json(output / "report.json", report)
        print(json.dumps({key: report[key] for key in ("status", "kind", "optimizer_updates_this_invocation",
                                                      "network_training_budget_consumed")}, indent=2))


if __name__ == "__main__":
    main()
