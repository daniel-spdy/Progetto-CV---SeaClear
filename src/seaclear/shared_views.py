"""Viste alternate e valutazione di una sola rete C, senza modificare i target.

La media e calcolata sulle probabilita float32 nella geometria del modello,
poi il valutatore condiviso rimuove il padding, riproietta e applica la soglia.
Le tre predizioni provengono sempre dallo stesso stato dei pesi.
"""

import csv
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image
import torch
from torch.utils.data import default_collate

from .data import read_sample
from .enhancement import EnhancedDataset
from .evaluate import binary_counts, original_probability, scores


VIEWS = ("C_RAW", "C_ENHANCED", "C_MEAN")


class AlternatingViewLoader:
    """Consuma un solo ordine di ID, alternando le viste sui passi riusciti.

    La parita riparte dagli aggiornamenti salvati, non dall'inizio del processo.
    Un batch privo di pixel validi non avanza ne Adam ne l'alternanza. Il ramo
    Enhanced rilegge l'RGB tramite il lettore verificato: il costo e misurato.
    """

    def __init__(self, loader, recipe, *, updates=0):
        self.loader, self.dataset, self.updates = loader, loader.dataset, updates
        self.enhanced = EnhancedDataset(self.dataset, recipe)
        self.by_id = {r["sample_id"]: i for i, r in enumerate(self.dataset.rows)}

    def __iter__(self):
        for raw in self.loader:
            view = "C_RAW" if self.updates % 2 == 0 else "C_ENHANCED"
            batch = raw if view == "C_RAW" else default_collate(
                [self.enhanced[self.by_id[sid]] for sid in raw["sample_id"]])
            batch["training_view"] = view
            yield batch
            if batch["valid"].any():
                self.updates += 1


class PairedValidationDataset:
    """Conserva i metadati RAW e affianca l'ingresso Enhanced dello stesso ID."""

    def __init__(self, raw, recipe):
        self.raw, self.enhanced = raw, EnhancedDataset(raw, recipe)
        self.root, self.rows = raw.root, raw.rows

    def __len__(self):
        return len(self.raw)

    def __getitem__(self, index):
        a, b = self.raw[index], self.enhanced[index]
        for key in a:
            if key != "image" and not np.array_equal(a[key], b[key]):
                raise ValueError("Viste non allineate: " + key)
        a["enhanced_image"] = b["image"]
        return a


def probabilities(model, batch):
    """Due forward dello stesso modello, media delle probabilita e non dei logits."""
    raw = model(batch["image"]).softmax(1)[:, 1].cpu().numpy().astype(np.float32)
    enhanced = model(batch["enhanced_image"]).softmax(1)[:, 1].cpu().numpy().astype(np.float32)
    return {"C_RAW": raw, "C_ENHANCED": enhanced,
            "C_MEAN": (raw + enhanced) * np.float32(.5)}


def validate_shared(model, loader, size, thresholds):
    """IoU aggregata della media per il checkpoint; conserva anche le singole viste."""
    totals = {view: {float(t): {k: 0 for k in ("tp", "fp", "fn", "tn")} for t in thresholds} for view in VIEWS}
    by_id = {r["sample_id"]: r for r in loader.dataset.rows}
    model.eval()
    with torch.inference_mode():
        for batch in loader:
            maps = probabilities(model, batch)
            for i, sid in enumerate(batch["sample_id"]):
                _, masks = read_sample(loader.dataset.root, by_id[sid])
                for view in VIEWS:
                    p = original_probability(maps[view][i], batch["original_hw"][i].tolist(),
                                             batch["resized_hw"][i].tolist(), batch["padding_ltrb"][i].tolist(), size)
                    for threshold in thresholds:
                        counts = binary_counts(p, np.asarray(masks["target"]), np.asarray(masks["valid"]), threshold)
                        for k, value in counts.items():
                            totals[view][float(threshold)][k] += value
    result = []
    for t in thresholds:
        per_view = {view: {"threshold": float(t), **scores(totals[view][float(t)])} for view in VIEWS}
        result.append({**per_view["C_MEAN"], "selection_view": "C_MEAN", "views": per_view})
    return result


def export_shared(model, loader, output, size, thresholds):
    """Esporta tre indici standard, da due sole mappe calcolate per ogni frame."""
    output = Path(output)
    rows = {view: [] for view in VIEWS}
    geometry = []
    for view in VIEWS:
        for folder in ("probabilities", "masks"):
            (output / view / folder).mkdir(parents=True)
    model.eval()
    begin = perf_counter()
    forward_seconds = 0.0
    with torch.inference_mode():
        for batch in loader:
            tick = perf_counter()
            maps = probabilities(model, batch)
            forward_seconds += perf_counter() - tick
            for i, sid in enumerate(batch["sample_id"]):
                metadata = {k: batch[k][i].tolist() for k in ("original_hw", "resized_hw", "padding_ltrb")}
                geometry.append({"sample_id": sid, **metadata, "mask_path": f"masks/{sid}.png", "probability_shape": [size, size]})
                for view in VIEWS:
                    values = maps[view][i]
                    if not np.isfinite(values).all() or not ((values >= 0) & (values <= 1)).all():
                        raise ValueError("Probabilita non valide: " + sid)
                    relative = f"probabilities/{sid}.npy"
                    np.save(output / view / relative, values, allow_pickle=False)
                    p = original_probability(values, metadata["original_hw"], metadata["resized_hw"], metadata["padding_ltrb"], size)
                    Image.fromarray((p >= thresholds[view]).astype(np.uint8)).save(output / view / f"masks/{sid}.png")
                    rows[view].append({"sample_id": sid, "probability_path": relative})
    for view in VIEWS:
        with (output / view / "index.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=("sample_id", "probability_path"))
            writer.writeheader()
            writer.writerows(rows[view])
    return {"views": {view: {"samples": len(rows[view]), "threshold": thresholds[view], "geometry": geometry,
                             "index": (output / view / "index.csv").as_posix()} for view in VIEWS},
            "model_forward_seconds": forward_seconds, "inference_and_export_seconds": perf_counter() - begin,
            "fusion": "float32_probability_mean_at_model_resolution_before_reprojection"}
