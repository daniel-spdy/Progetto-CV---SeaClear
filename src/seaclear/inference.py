"""Inferenza A/B/C da soli RGB e migliori consegnati, senza stato di training.

L'ingresso minimo e un CSV con sample_id e path relativo alla sua cartella.
Le annotazioni, l'inizializzazione e i manifest di training non sono letti.
"""

import csv
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import random
import sys
from time import perf_counter

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import numpy as np
from PIL import Image
import torch
from torch.utils.data import DataLoader

from .data import relative_file
from .enhancement import enhance_rgb, load_recipe
from .model import MobileNetUNet
from .predict import export_probabilities
from .shared_views import export_shared


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class RGBDataset:
    """Riproduce il letterbox ufficiale leggendo esclusivamente immagini RGB."""

    def __init__(self, manifest, config, recipe, view):
        self.root, self.config, self.recipe, self.view = Path(manifest).parent, config, recipe, view
        with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
            self.rows = list(csv.DictReader(stream))
        if not self.rows or len({r["sample_id"] for r in self.rows}) != len(self.rows):
            raise ValueError("Manifest RGB vuoto o con ID duplicati.")
        for row in self.rows:
            sid = row["sample_id"]
            if not sid or any(c in sid for c in "/\\:") or sid in {".", ".."}:
                raise ValueError("ID non valido per esportare file.")
            if row.get("split") == "test" or row.get("site", "").lower() == "lokrum" or "lokrum" in row["path"].lower():
                raise ValueError("Questo profilo di sviluppo non autorizza Lokrum.")
            path = relative_file(self.root, row["path"])
            if row.get("sha256") and sha256(path) != row["sha256"]:
                raise ValueError("RGB diverso dal manifest: " + sid)

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        with Image.open(relative_file(self.root, row["path"])) as image:
            if image.mode != "RGB":
                raise ValueError("Attesa immagine RGB.")
            rgb = image.copy()
        size = self.config["size"]
        width, height = rgb.size
        scale = size / max(width, height)
        resized = (max(1, round(width * scale)), max(1, round(height * scale)))
        left, top = (size - resized[0]) // 2, (size - resized[1]) // 2

        def tensor(image):
            canvas = Image.new("RGB", (size, size), 0)
            canvas.paste(image.resize(resized, Image.Resampling.BILINEAR), (left, top))
            values = (np.asarray(canvas).astype(np.float32) / 255 - np.asarray(self.config["mean"], np.float32)) / np.asarray(self.config["std"], np.float32)
            return np.ascontiguousarray(values.transpose(2, 0, 1))

        result = {"sample_id": row["sample_id"], "original_hw": np.array([height, width]),
                  "resized_hw": np.array(resized[::-1]),
                  "padding_ltrb": np.array([left, top, size - resized[0] - left, size - resized[1] - top])}
        result["image"] = tensor(rgb)
        if self.view != "raw":
            enhanced, _ = enhance_rgb(rgb, self.recipe)
            enhanced_tensor = tensor(Image.fromarray(enhanced))
            if self.view == "paired":
                result["enhanced_image"] = enhanced_tensor
            else:
                result["image"] = enhanced_tensor
        return result


class DeviceLoader:
    """Trasferisce solo gli ingressi; geometria e ID restano sulla CPU."""

    def __init__(self, loader, device):
        self.loader, self.device = loader, device

    def __iter__(self):
        for batch in self.loader:
            for key in ("image", "enhanced_image"):
                if key in batch:
                    batch[key] = batch[key].to(self.device)
            yield batch


def run_inference(config_path, bundle, manifest, output, requested_device="auto"):
    cfg, bundle, manifest, output = load(config_path), Path(bundle).resolve(), Path(manifest).resolve(), Path(output).resolve()
    if cfg["scope"] != "development_only":
        raise ValueError("Profilo diverso da quello di sviluppo implementato.")
    if output.exists() or output == bundle or output.is_relative_to(bundle) or output == manifest.parent:
        raise ValueError("Usare una nuova cartella di output, distinta da pesi e ingressi.")
    receipt = load(bundle / "receipt.json")
    for name, digest in receipt.items():
        if sha256(relative_file(bundle, name)) != digest:
            raise ValueError("Bundle alterato: " + name)
    if load(bundle / "config.json") != cfg:
        raise ValueError("Configurazione diversa da quella del bundle.")
    for name, key in (("model.py", "model_source_sha256"), ("enhancement.py", "enhancement_source_sha256")):
        # Git puo convertire LF/CRLF senza cambiare il contenuto del sorgente.
        raw = Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n")
        if cfg[key] not in {hashlib.sha256(raw).hexdigest(), hashlib.sha256(raw.replace(b"\n", b"\r\n")).hexdigest()}:
            raise ValueError("Sorgente diverso da quello consegnato: " + name)
    available = torch.cuda.is_available()
    if requested_device not in {"auto", "cpu", "cuda"} or requested_device == "cuda" and not available:
        raise ValueError("CUDA richiesta ma non disponibile, oppure dispositivo non valido.")
    device = "cuda" if requested_device == "cuda" or requested_device == "auto" and available else "cpu"
    torch.set_num_threads(cfg["torch_threads"])
    torch.use_deterministic_algorithms(True)
    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    torch.manual_seed(cfg["seed"])
    if device == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
    recipe = load_recipe(bundle / "recipe.json")
    output.mkdir(parents=True)
    reports = {}
    started = perf_counter()
    for tag, spec in cfg["models"].items():
        checkpoint = bundle / (tag + ".pt")
        if sha256(checkpoint) != spec["checkpoint_sha256"]:
            raise ValueError("Pesi estranei alla consegna: " + tag)
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if state["kind"] != "baseline_best" or state["config"]["method"] != tag:
            raise ValueError("Tipo o metodo del checkpoint non coerenti.")
        for key in ("size", "mean", "std", "batch_size", "torch_threads", "seed"):
            if state["config"][key] != cfg[key]:
                raise ValueError("Preprocessing o profilo cambiati: " + key)
        thresholds = state.get("selected_thresholds", {tag: state["selected_threshold"]})
        if thresholds != spec["thresholds"]:
            raise ValueError("Soglie diverse da quelle consegnate.")
        if tag != "A_RAW" and state["config"]["enhancement_recipe"] != recipe:
            raise ValueError("Ricetta diversa dai pesi consegnati.")
        model = MobileNetUNet(weights=None, freeze_encoder=True)
        model.load_state_dict(state["model_state"], strict=True)
        model.to(device).eval()
        view = {"A_RAW": "raw", "B_ENHANCED": "enhanced", "C_SHARED": "paired"}[tag]
        dataset = RGBDataset(manifest, cfg, recipe, view)
        loader = DeviceLoader(DataLoader(dataset, batch_size=cfg["batch_size"], shuffle=False, num_workers=0), device)
        tick = perf_counter()
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize()
        if tag == "C_SHARED":
            result = export_shared(model, loader, output, cfg["size"], thresholds)
        else:
            destination = output / tag
            destination.mkdir()
            result = export_probabilities(model, loader, destination, cfg["size"], thresholds[tag])
        if device == "cuda":
            torch.cuda.synchronize()
        reports[tag] = {"seconds": perf_counter() - tick, "export": result,
                        "checkpoint_sha256": sha256(checkpoint), "selected_epoch": state["selected_epoch"],
                        "weights_unchanged": sha256(checkpoint) == spec["checkpoint_sha256"]}
        if device == "cuda":
            reports[tag]["peak_allocated_bytes"] = torch.cuda.max_memory_allocated()
        del model, state
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "scope": cfg["scope"], "requested_device": requested_device, "device": device,
              "cuda_available": available, "gpu_name": torch.cuda.get_device_name(0) if available else None,
              "torch_cuda_version": torch.version.cuda, "python": platform.python_version(), "platform": platform.platform(),
              "executable": sys.executable,
              "versions": {p: version(p) for p in ("torch", "torchvision", "numpy", "Pillow", "opencv-python-headless")},
              "models": reports, "seconds_total": perf_counter() - started,
              "manifest_sha256": sha256(manifest), "config_sha256": sha256(config_path),
              "bundle_receipt_sha256": sha256(bundle / "receipt.json"),
              "source_sha256": {p.name: sha256(p) for p in Path(__file__).parent.glob("*.py")},
              "source_directory": str(Path(__file__).parent.resolve()),
              "optimizer_updates": 0, "network_training_budget_consumed": 0, "Lokrum_opened": False}
    (output / "report.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return result
