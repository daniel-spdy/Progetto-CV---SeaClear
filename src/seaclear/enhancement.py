"""Correzione cromatica ripetibile, indipendente dalle annotazioni.

La vista Enhanced usa la geometria gia verificata di PilotDataset. La ricetta
agisce sull'RGB originale: padding, target e validita non entrano nelle statistiche
del White Balance. L'originale non viene sovrascritto.
"""

from importlib.metadata import version
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from seaclear.data import relative_file


def load_recipe(path):
    """Rifiuta opzioni non implementate e ambienti OpenCV differenti."""
    recipe = json.loads(Path(path).read_text(encoding="utf-8"))
    wb, clahe = recipe["white_balance"], recipe["clahe"]
    if (recipe["input"] != "RGB_uint8_original_resolution"
            or recipe["placement"] != "before_shared_letterbox_and_imagenet_normalization"
            or wb["method"] != "gray_world_on_encoded_rgb"
            or wb["quantization"] != "clip_0_255_then_numpy_rint_uint8"
            or clahe["color_space"] != "OpenCV_RGB2LAB_uint8" or clahe["channel"] != "L_only"):
        raise ValueError("Ricetta o ordine delle trasformazioni non supportato.")
    values = (wb["gain_min"], wb["gain_max"], wb["epsilon"], clahe["clip_limit"])
    if (not all(np.isfinite(v) for v in values)
            or not 0 < wb["gain_min"] <= 1 <= wb["gain_max"]
            or wb["epsilon"] <= 0 or clahe["clip_limit"] <= 0):
        raise ValueError("Guadagni, epsilon o limite CLAHE non validi.")
    grid = clahe["tile_grid_size"]
    if len(grid) != 2 or not all(type(v) is int and v > 0 for v in grid):
        raise ValueError("La griglia CLAHE richiede due interi positivi.")
    if recipe["opencl"] is not False or type(recipe["opencv_threads"]) is not int or recipe["opencv_threads"] < 1:
        raise ValueError("Usare CPU, OpenCL disattivato e un numero positivo di thread.")
    if (recipe["opencv_distribution"] != "opencv-python-headless"
            or version(recipe["opencv_distribution"]) != recipe["opencv_distribution_version"]):
        raise ValueError("Installare la versione OpenCV indicata nella ricetta.")
    # Il limite evita che OpenCV occupi tutti i thread durante il training CPU.
    cv2.setNumThreads(recipe["opencv_threads"])
    cv2.ocl.setUseOpenCL(False)
    return recipe


def rgb_array(image):
    """Accetta solo RGB uint8 e rifiuta input vuoti o array ambigui."""
    rgb = np.asarray(image)
    if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 1:
        raise ValueError("Attesa immagine RGB uint8 non vuota con tre canali.")
    if isinstance(image, Image.Image) and image.mode != "RGB":
        raise ValueError("La modalita Pillow deve essere RGB.")
    return rgb


def white_balance_rgb(image, recipe):
    """Calcola Gray World sul singolo frame, con limiti espliciti ai guadagni.

    Le medie riguardano i valori RGB codificati, senza linearizzazione sRGB.
    Un frame nero ha guadagni unitari; un canale nullo non causa divisioni per zero.
    Il clipping misura i valori fuori intervallo prima dell'arrotondamento.
    """
    rgb = rgb_array(image)
    wb = recipe["white_balance"]
    means = rgb.mean(axis=(0, 1), dtype=np.float64)
    requested = np.ones(3) if means.max() == 0 else means.mean() / np.maximum(means, wb["epsilon"])
    gains = np.clip(requested, wb["gain_min"], wb["gain_max"])
    scaled = rgb.astype(np.float64) * gains
    result = np.rint(np.clip(scaled, 0, 255)).astype(np.uint8)
    return result, {"means_rgb": means.tolist(), "requested_gains_rgb": requested.tolist(),
                    "gains_rgb": gains.tolist(),
                    "clipped_channel_fraction": float(((scaled < 0) | (scaled > 255)).mean()),
                    "clipped_pixel_fraction": float(((scaled < 0) | (scaled > 255)).any(axis=2).mean())}


def enhance_rgb(image, recipe):
    """Applica WB e poi CLAHE soltanto a L; restituisce RGB uint8 e diagnostica."""
    balanced, diagnostics = white_balance_rgb(image, recipe)
    lab = cv2.cvtColor(balanced, cv2.COLOR_RGB2LAB)
    corrected = lab.copy()
    clahe = recipe["clahe"]
    operator = cv2.createCLAHE(clipLimit=clahe["clip_limit"], tileGridSize=tuple(clahe["tile_grid_size"]))
    corrected[:, :, 0] = operator.apply(lab[:, :, 0])
    # I canali a e b restano identici nello spazio Lab; il ritorno RGB puo saturare.
    result = cv2.cvtColor(corrected, cv2.COLOR_LAB2RGB)
    diagnostics["lab_chroma_unchanged_before_rgb_conversion"] = bool(np.array_equal(lab[:, :, 1:], corrected[:, :, 1:]))
    return result, diagnostics


class EnhancedDataset:
    """Aggiunge una vista al lettore condiviso, preservando tutti gli altri campi.

    Il lettore RAW non viene modificato. Questa versione rilegge l'RGB originale
    dopo la lettura condivisa: il costo aggiuntivo va incluso nei tempi di B.
    Target, validita, metadati e ordine degli ID provengono dal medesimo lettore.
    """

    def __init__(self, dataset, recipe):
        self.dataset, self.recipe = dataset, recipe
        self.root, self.rows = dataset.root, dataset.rows
        self.size, self.mean, self.std = dataset.size, dataset.mean, dataset.std

    def __len__(self):
        return len(self.dataset)

    def __getitem__(self, index):
        sample = self.dataset[index]
        with Image.open(relative_file(self.root, self.rows[index]["path"])) as rgb:
            enhanced, _ = enhance_rgb(rgb, self.recipe)
        height, width = map(int, sample["resized_hw"])
        left, top, _, _ = map(int, sample["padding_ltrb"])
        canvas = Image.new("RGB", (self.size, self.size), 0)
        canvas.paste(Image.fromarray(enhanced).resize((width, height), Image.Resampling.BILINEAR), (left, top))
        normalized = (np.asarray(canvas).astype(np.float32) / 255 - self.mean) / self.std
        sample["image"] = np.ascontiguousarray(normalized.transpose(2, 0, 1))
        return sample
