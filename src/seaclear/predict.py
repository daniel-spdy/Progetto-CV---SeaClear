"""Esporta probabilità e maschere dal checkpoint nel contratto di Emilio.

Il modello riceve solo le immagini. La geometria serve a riproiettare le
probabilità; le annotazioni non vengono passate al segmentatore.
"""

import csv
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image
import torch

from .evaluate import original_probability


def export_probabilities(model, loader, output, size, threshold):
    """Salva NPY float32 alla risoluzione del modello e PNG nella geometria originale."""
    output = Path(output)
    (output / "probabilities").mkdir()
    (output / "masks").mkdir()
    rows, geometry = [], []
    forward_seconds = 0.0
    start = perf_counter()
    model.eval()
    with torch.inference_mode():
        for batch in loader:
            begin = perf_counter()
            probability = model(batch["image"]).softmax(dim=1)[:, 1].cpu().numpy()
            forward_seconds += perf_counter() - begin
            for index, sid in enumerate(batch["sample_id"]):
                array = probability[index].astype(np.float32)
                if not np.isfinite(array).all() or not ((array >= 0) & (array <= 1)).all():
                    raise ValueError("Probabilità non valide per " + sid)
                relative = f"probabilities/{sid}.npy"
                np.save(output / relative, array, allow_pickle=False)
                rows.append({"sample_id": sid, "probability_path": relative})
                metadata = {key: batch[key][index].tolist()
                            for key in ("original_hw", "resized_hw", "padding_ltrb")}
                # La soglia si applica dopo rimozione del padding e resize, come nel valutatore.
                original = original_probability(array, metadata["original_hw"],
                                                metadata["resized_hw"], metadata["padding_ltrb"], size)
                mask_path = f"masks/{sid}.png"
                Image.fromarray((original >= threshold).astype(np.uint8)).save(output / mask_path)
                geometry.append({"sample_id": sid, **metadata, "mask_path": mask_path,
                                 "probability_shape": list(array.shape)})
    with (output / "index.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("sample_id", "probability_path"))
        writer.writeheader()
        writer.writerows(rows)
    return {"samples": len(rows), "geometry": geometry,
            "model_forward_seconds": forward_seconds,
            "inference_and_export_seconds": perf_counter() - start,
            "probability_geometry": "model_resolution_with_padding",
            "binary_mask_geometry": "original_resolution", "threshold": threshold}
