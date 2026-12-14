"""Maschere COCO e lettura del pacchetto pilota con NumPy e Pillow.

Il lettore restituisce gli stessi campi della fixture di Daniel. Gli array NumPy
sono convertibili in tensori dal collate standard di un DataLoader PyTorch.
"""

import csv
import math
from pathlib import Path, PurePosixPath

import numpy as np
from PIL import Image
from pycocotools import mask as coco_mask


VALIDITY_POLICY = "annotated_only_exclude_cross_group_overlap_v1"


def rasterize_groups(annotations, category_groups, height, width):
    """Usa la rasterizzazione di COCO e unisce le istanze per gruppo.

    Nel pilota il fondo senza annotazioni e i conflitti debris/negativi sono
    ignorati. I poligoni originali restano ricostruibili dal JSON del pacchetto.
    """
    groups = {name: np.zeros((height, width), dtype=bool)
              for name in ("debris", "bio", "robot")}
    for annotation in annotations:
        group = category_groups[annotation["category_id"]]
        segmentation = annotation["segmentation"]
        if annotation.get("iscrowd", 0) != 0:
            raise ValueError("Il pilota accetta solo istanze poligonali non crowd.")
        if not isinstance(segmentation, list) or not segmentation:
            raise ValueError("Segmentazione poligonale vuota o non supportata.")
        for polygon in segmentation:
            if not isinstance(polygon, list) or len(polygon) < 6 or len(polygon) % 2:
                raise ValueError("Poligono con un numero di coordinate non valido.")
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in polygon):
                raise ValueError("Coordinate non numeriche o non finite.")
            if not all(0 <= x <= width and 0 <= y <= height
                       for x, y in zip(polygon[::2], polygon[1::2])):
                raise ValueError("Coordinate fuori immagine.")
        rle = coco_mask.merge(coco_mask.frPyObjects(segmentation, height, width))
        groups[group] |= coco_mask.decode(rle).astype(bool)
    negative = groups["bio"] | groups["robot"]
    conflict = groups["debris"] & negative
    valid = (groups["debris"] | negative) & ~conflict
    return {"target": groups["debris"].astype(np.uint8),
            "valid": valid.astype(np.uint8),
            "bio": groups["bio"].astype(np.uint8),
            "robot": groups["robot"].astype(np.uint8),
            "conflict": conflict.astype(np.uint8)}


def relative_file(root, name):
    """Richiede un percorso relativo interno al pacchetto, anche dopo i symlink."""
    relative = PurePosixPath(name)
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if not name or "\\" in name or ":" in name or relative.is_absolute() or not path.is_relative_to(root):
        raise ValueError(f"Percorso non ammesso nel pacchetto: {name}")
    return path


def read_sample(root, row):
    """Legge originali e PNG discreti verificandone forma e valori."""
    with Image.open(relative_file(root, row["path"])) as image:
        if image.mode != "RGB":
            raise ValueError("L'immagine deve essere RGB.")
        rgb = image.copy()
    masks = {}
    for name in ("target", "valid", "bio", "robot"):
        field = "mask_path" if name == "target" else f"{name}_path"
        with Image.open(relative_file(root, row[field])) as image:
            values = np.asarray(image)
            if image.mode != "L" or image.size != rgb.size or not np.isin(values, (0, 1)).all():
                raise ValueError(f"Maschera {name} non allineata o con valori diversi da 0/1.")
            masks[name] = image.copy()
    return rgb, masks


class PilotDataset:
    """Dataset indicizzabile utilizzabile con DataLoader o senza PyTorch.

    Ogni elemento contiene image float32 CHW, target int64 HW e valid bool HW.
    La selezione dello split e della policy evita di mischiare training e validation.
    """

    def __init__(self, manifest, *, split, size=256,
                 mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)):
        manifest = Path(manifest).resolve()
        self.root = manifest.parent
        if split not in {"train", "val"} or not isinstance(size, int) or size <= 0:
            raise ValueError("Il pilota richiede split train/val e size intero positivo.")
        with manifest.open(encoding="utf-8-sig", newline="") as stream:
            all_rows = list(csv.DictReader(stream))
        if len({r["sample_id"] for r in all_rows}) != len(all_rows):
            raise ValueError("sample_id duplicato nel manifest.")
        for row in all_rows:
            if (row["site"], row["split"]) not in {("Bistrina", "train"), ("Slano", "val")}:
                raise ValueError("Sito o split estraneo al pilota di sviluppo.")
            if row.get("validity_policy") != VALIDITY_POLICY:
                raise ValueError("Policy di validita non riconosciuta.")
        self.rows = [row for row in all_rows if row["split"] == split]
        if not self.rows:
            raise ValueError("Nessun campione per lo split richiesto.")
        self.size = size
        self.mean = np.asarray(mean, dtype=np.float32)
        self.std = np.asarray(std, dtype=np.float32)
        if (self.mean.shape != (3,) or self.std.shape != (3,) or not np.isfinite(self.mean).all()
                or not np.isfinite(self.std).all() or not (self.std > 0).all()):
            raise ValueError("Media e deviazione devono avere tre valori finiti, con std positiva.")

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        rgb, masks = read_sample(self.root, row)
        width, height = rgb.size
        scale = self.size / max(width, height)
        resized = (max(1, round(width * scale)), max(1, round(height * scale)))
        left, top = (self.size - resized[0]) // 2, (self.size - resized[1]) // 2
        arrays = {}
        for name, image in {"image": rgb, **masks}.items():
            interpolation = Image.Resampling.BILINEAR if name == "image" else Image.Resampling.NEAREST
            canvas = Image.new(image.mode, (self.size, self.size), 0)
            canvas.paste(image.resize(resized, interpolation), (left, top))
            arrays[name] = np.array(canvas)
        normalized = (arrays["image"].astype(np.float32) / 255 - self.mean) / self.std
        return {"sample_id": row["sample_id"],
                "image": np.ascontiguousarray(normalized.transpose(2, 0, 1)),
                "target": arrays["target"].astype(np.int64),
                "valid": arrays["valid"].astype(bool),
                "bio": arrays["bio"].astype(bool), "robot": arrays["robot"].astype(bool),
                "original_hw": np.array([height, width], dtype=np.int64),
                "resized_hw": np.array([resized[1], resized[0]], dtype=np.int64),
                "padding_ltrb": np.array([left, top, self.size - resized[0] - left,
                                          self.size - resized[1] - top], dtype=np.int64)}
