"""Inferenza CPU della campagna congelata, senza annotazioni o nuovi parametri.

Il lettore finale condivide esattamente il preprocessing del lettore RGB
congelato. Cambia soltanto l'autorizzazione allo split: Lokrum richiede la
ricevuta originale, il registro di accesso e la prova precedente su Slano.
"""

import csv
import hashlib
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import random
from time import perf_counter

from .inference import RGBDataset, DeviceLoader, load, sha256
from .data import relative_file
from .enhancement import load_recipe
from .model import MobileNetUNet
from .predict import export_probabilities
from .shared_views import export_shared
import numpy as np
import torch
from torch.utils.data import DataLoader


class CampaignDataset(RGBDataset):
    """Riusa __getitem__ congelato, verificando i cento ID di test registrati."""

    def __init__(self, manifest, config, recipe, view, expected_ids, split):
        if split == "val":
            super().__init__(manifest, config, recipe, view)
        else:
            self.root, self.config, self.recipe, self.view = Path(manifest).parent, config, recipe, view
            with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
                self.rows = list(csv.DictReader(stream))
            for row in self.rows:
                if row["site"] != "Lokrum" or row["split"] != "test":
                    raise ValueError("Il lettore finale accetta solo i RGB Lokrum registrati.")
                sid = row["sample_id"]
                if not sid or sid in {".", ".."} or any(c in sid for c in "/\\:"):
                    raise ValueError("ID non valido.")
                if sha256(relative_file(self.root, row["path"])) != row["sha256"]:
                    raise ValueError("RGB diverso dal manifest.")
        if [r["sample_id"] for r in self.rows] != expected_ids or len(set(expected_ids)) != len(expected_ids):
            raise ValueError("ID, numero o ordine diversi dalla campagna.")


def run_campaign(workspace, output, split):
    workspace, output = Path(workspace).resolve(), Path(output).resolve()
    if output.exists() or output == workspace or output.is_relative_to(workspace / "bundle"):
        raise ValueError("Scegliere una cartella di predizioni nuova.")
    bundle = workspace / "bundle"
    for name, digest in load(bundle / "receipt.json").items():
        if sha256(relative_file(bundle, name)) != digest:
            raise ValueError("Bundle della campagna alterato: " + name)
    protocol = load(bundle / "final_protocol.json")
    cfg = load(bundle / "config.json")
    proof = load(bundle / "campaign_inputs.json")
    if split != proof["split"] or proof["scientific_device"] != "cpu":
        raise ValueError("Split o dispositivo diversi dalla preparazione.")
    manifest = workspace / "inputs/manifest.csv"
    if sha256(manifest) != proof["rgb_manifest_sha256"]:
        raise ValueError("Manifest RGB modificato dopo la ricezione.")
    for name, digest in proof["runtime_source_sha256_LF"].items():
        data = (workspace / "code" / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Codice cambiato dopo la preparazione: " + name)
    if split == "test":
        access = load(bundle / "daniel_access.json")
        validation = load(bundle / "pipeline_validation.json")
        if access["campaign_id"] != proof["campaign_id"] or validation["status"] != "PASSED" or validation["identical_npy"] != 250 or validation["identical_png"] != 250:
            raise ValueError("Manca il riscontro Slano della pipeline finale.")
        if validation["runtime_source_sha256_LF"] != proof["runtime_source_sha256_LF"]:
            raise ValueError("Pipeline diversa da quella collaudata su Slano.")
    # Stessi seed, thread e precisione della prova Slano e del profilo congelato.
    torch.set_num_threads(cfg["torch_threads"])
    torch.use_deterministic_algorithms(True)
    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    torch.manual_seed(cfg["seed"])
    recipe = load_recipe(bundle / "recipe.json")
    output.mkdir(parents=True)
    models = {}
    started = perf_counter()
    for tag, spec in cfg["models"].items():
        checkpoint = bundle / (tag + ".pt")
        if sha256(checkpoint) != protocol["checkpoints"][tag]["checkpoint_best_sha256"]:
            raise ValueError("Checkpoint diverso dal congelamento.")
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        thresholds = state.get("selected_thresholds", {tag: state["selected_threshold"]})
        if state["kind"] != "baseline_best" or state["config"]["method"] != tag or thresholds != protocol["checkpoints"][tag]["thresholds"]:
            raise ValueError("Tipo, metodo o soglie incoerenti.")
        for key in ("size", "mean", "std", "batch_size", "torch_threads", "seed"):
            if state["config"][key] != cfg[key]:
                raise ValueError("Profilo diverso dal congelamento: " + key)
        if tag != "A_RAW" and state["config"]["enhancement_recipe"] != recipe:
            raise ValueError("Ricetta diversa dai pesi.")
        # Si caricano solo i migliori consegnati, senza scaricare o aggiornare pesi.
        model = MobileNetUNet(weights=None, freeze_encoder=True)
        model.load_state_dict(state["model_state"], strict=True)
        model.eval()
        view = {"A_RAW": "raw", "B_ENHANCED": "enhanced", "C_SHARED": "paired"}[tag]
        dataset = CampaignDataset(manifest, cfg, recipe, view, proof["sample_ids"], split)
        loader = DeviceLoader(DataLoader(dataset, batch_size=cfg["batch_size"], shuffle=False, num_workers=0), "cpu")
        tick = perf_counter()
        if tag == "C_SHARED":
            export = export_shared(model, loader, output, cfg["size"], thresholds)
        else:
            destination = output / tag
            destination.mkdir()
            export = export_probabilities(model, loader, destination, cfg["size"], thresholds[tag])
        models[tag] = {"seconds": perf_counter() - tick, "export": export,
                       "checkpoint_sha256": sha256(checkpoint), "selected_epoch": state["selected_epoch"],
                       "weights_unchanged": sha256(checkpoint) == spec["checkpoint_sha256"]}
        del model, state
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "scope": "frozen_final_test" if split == "test" else "frozen_pipeline_validation",
              "campaign_id": proof["campaign_id"], "delivery_commit": proof["delivery_commit"],
              "device": "cpu", "models": models, "seconds_total": perf_counter() - started,
              "manifest_sha256": sha256(manifest), "bundle_receipt_sha256": sha256(bundle / "receipt.json"),
              "versions": {p: version(p) for p in ("torch", "torchvision", "numpy", "Pillow", "opencv-python-headless")},
              "python": platform.python_version(), "platform": platform.platform(),
              "runtime_source_sha256_LF": proof["runtime_source_sha256_LF"],
              "optimizer_updates": 0, "network_training_budget_consumed": 0, "Lokrum_opened": split == "test"}
    (output / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASSED", "split": split, "images": len(proof["sample_ids"]),
                      "seconds": result["seconds_total"], "optimizer_updates": 0}, indent=2))
    return result
