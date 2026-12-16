"""Prova tecnica del giorno 7 sulle due viste, senza attivare o addestrare C.

Usa soltanto il pacchetto artificiale del collaudo di B e l'inizializzazione
comune. Controlla batch alternato, stessa rete, due mappe e formato di export.
Le probabilita non costituiscono risultati scientifici di un modello C.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset

from seaclear.baseline import sha256
from seaclear.data import PilotDataset
from seaclear.enhancement import EnhancedDataset, load_recipe
from seaclear.model import MobileNetUNet
from seaclear.predict import export_probabilities
from seaclear.train import seed_everything


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=Path("outputs/giorno-06-B-sintetico/package"))
    parser.add_argument("--output", type=Path, default=Path("outputs/giorno-07-due-viste-sintetico"))
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    config = json.loads((ROOT / "configs/baseline_ab_cpu.json").read_text(encoding="utf-8"))
    raw = PilotDataset(ROOT / args.fixture / "manifest.csv", split="val", size=256)
    if any(r["source_url"] != "synthetic://fixture" or r["dataset_version"] != "synthetic-baseline-v1" for r in raw.rows):
        raise ValueError("La prova tecnica accetta soltanto fixture artificiali.")
    enhanced = EnhancedDataset(raw, load_recipe(ROOT / "configs/enhancement_wb_clahe.json"))
    loaders = {name: DataLoader(Subset(ds, [0, 1]), batch_size=2, shuffle=False)
               for name, ds in (("RAW", raw), ("Enhanced", enhanced))}
    batches = {name: next(iter(loader)) for name, loader in loaders.items()}
    a, b = batches["RAW"], batches["Enhanced"]
    if any(not torch.equal(a[k], b[k]) for k in ("target", "valid", "original_hw", "resized_hw", "padding_ltrb")) or a["sample_id"] != b["sample_id"]:
        raise ValueError("Le due viste non sono allineate.")
    if torch.equal(a["image"], b["image"]):
        raise ValueError("La fixture non esercita due viste diverse.")
    seed_everything(config["seed"], config["torch_threads"])
    model = MobileNetUNet(weights=None, freeze_encoder=True)
    initial = torch.load(ROOT / config["initialization_checkpoint"], map_location="cpu", weights_only=True)
    model.load_state_dict(initial["model_state"])
    model.eval()
    with torch.inference_mode():
        paired = {name: model(batch["image"]).softmax(1)[:, 1] for name, batch in batches.items()}
        # Un batch misto esercita l'alternanza senza introdurre un secondo modello.
        mixed = torch.stack([a["image"][0], b["image"][1]])
        mixed_probability = model(mixed).softmax(1)[:, 1]
        if not torch.allclose(mixed_probability[0], paired["RAW"][0], atol=1e-6, rtol=1e-6) or not torch.allclose(mixed_probability[1], paired["Enhanced"][1], atol=1e-6, rtol=1e-6):
            raise ValueError("Il batch alternato non preserva le probabilita delle viste.")
    if not all(torch.equal(v, initial["model_state"][k]) for k, v in model.state_dict().items()):
        raise ValueError("Pesi o buffer modificati durante la prova tecnica.")
    output.mkdir(parents=True)
    exports = {}
    for name, loader in loaders.items():
        destination = output / name
        destination.mkdir()
        exports[name] = export_probabilities(model, loader, destination, 256, .5)
        for i, sid in enumerate(a["sample_id"]):
            values = np.load(destination / "probabilities" / (sid + ".npy"), allow_pickle=False)
            if values.dtype != np.float32 or not np.array_equal(values, paired[name][i].numpy()):
                raise ValueError("Scambio delle probabilita non coerente con il forward.")
    report = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "sample_ids": a["sample_id"],
              "source": "Fixture sintetiche, inizializzazione comune non addestrata",
              "batch_shape": list(mixed.shape), "probability_shape_each_view": list(paired["RAW"].shape),
              "aligned_views_and_targets": True, "alternating_batch_verified": True,
              "two_probability_exports_verified": True, "weights_and_buffers_unchanged": True,
              "exports": exports, "optimizer_updates": 0, "network_training_budget_consumed": 0,
              "C_activated": False, "source_sha256": sha256(Path(__file__)),
              "limits": ["Sola verifica tecnica prevista al giorno 7; nessun risultato di C.",
                         "Attivazione di C rinviata al checkpoint del giorno 8; fusione non attivata."]}
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "exports"}, indent=2))


if __name__ == "__main__":
    main()
