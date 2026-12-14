"""Campioni esclusivamente sintetici nel formato condiviso manifest/PNG.

Il modulo non interpreta annotazioni reali e non sostituisce data.py di Emilio.
"""

import csv
from pathlib import Path, PurePosixPath

import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset


def make_fixture(root, seed):
    """Genera tre esempi sintetici ripetibili senza utilizzare dati reali."""
    root = Path(root)
    folder = root / "data"
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    rows = []
    for index, (height, width) in enumerate(((96, 160), (144, 96), (128, 192))):
        sample_id = f"synthetic_{index:02d}"
        target = np.zeros((height, width), dtype=np.uint8)
        if index != 1:  # Il campione di indice 1 è un'immagine interamente negativa.
            target[height // 4:3 * height // 4, width // 4:3 * width // 4] = 1
        
        valid = np.ones_like(target)

        if index == 2:
            valid[:, :width // 3] = 0  # La regione ignorata attraversa rifiuti e sfondo.
        
        rgb = rng.integers(10, 100, size=(height, width, 3), dtype=np.uint8)
        rgb[target == 1] = (220, 100, 30)
        paths = {"path": f"data/{sample_id}.png",
                 "mask_path": f"data/{sample_id}_target.png",
                 "valid_path": f"data/{sample_id}_valid.png"}
        for key, array in (("path", rgb), ("mask_path", target), ("valid_path", valid)):
            Image.fromarray(array).save(root / paths[key])
        rows.append({
            "sample_id": sample_id, **paths, "group_id": sample_id,
            "split": "train", "source_url": "acquisizione_locale",
            "license": "synthetic_project_fixture", "label_path": "",
            "site": "SYNTHETIC", "camera": "SYNTHETIC",
            "source_image_id": str(index), "dataset_version": "synthetic-v1",
        })

    manifest = root / "manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return manifest


class SyntheticDataset(Dataset):
    """Legge i PNG e applica a immagine e maschere lo stesso resize con padding."""

    def __init__(self, manifest, *, size, mean, std):
        self.root = Path(manifest).resolve().parent
        with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
            self.rows = list(csv.DictReader(stream))
        if not self.rows or any(r.get("dataset_version") != "synthetic-v1" for r in self.rows):
            raise ValueError("This loader accepts only synthetic-v1 fixtures.")
        if len({r["sample_id"] for r in self.rows}) != len(self.rows):
            raise ValueError("Duplicate sample_id.")
        self.size = size
        self.mean = torch.tensor(mean, dtype=torch.float32)[:, None, None]
        self.std = torch.tensor(std, dtype=torch.float32)[:, None, None]

    def __len__(self):
        return len(self.rows)

    def read_image(self, name):
        relative = PurePosixPath(name)
        path = (self.root / relative).resolve()
        if "\\" in name or ":" in name or relative.is_absolute() or not path.is_relative_to(self.root):
            raise ValueError("Expected a relative path inside the fixture root.")
        with Image.open(path) as image:
            return image.copy()

    def __getitem__(self, index):
        row = self.rows[index]
        rgb = self.read_image(row["path"])
        target = self.read_image(row["mask_path"])
        valid = self.read_image(row["valid_path"])
        if rgb.mode != "RGB" or target.mode != "L" or valid.mode != "L":
            raise ValueError("Expected RGB and single-channel PNG masks.")
        if rgb.size != target.size or rgb.size != valid.size:
            raise ValueError("Original image and mask dimensions differ.")
        for mask in (target, valid):
            if not np.isin(np.asarray(mask), (0, 1)).all():
                raise ValueError("Mask values must be 0/1, not 0/255.")
        width, height = rgb.size

        # Un'unica geometria conserva le proporzioni e mantiene allineate le maschere.
        scale = self.size / max(width, height)
        resized = (max(1, round(width * scale)), max(1, round(height * scale)))
        left, top = (self.size - resized[0]) // 2, (self.size - resized[1]) // 2
        tensors = []
        
        # Il bilineare è adatto all'RGB; nearest-neighbor conserva i valori discreti 0/1.
        for image, interpolation in ((rgb, Image.Resampling.BILINEAR),
                                     (target, Image.Resampling.NEAREST),
                                     (valid, Image.Resampling.NEAREST)):
            # Lo zero nella validità esclude il padding dalla loss.
            canvas = Image.new(image.mode, (self.size, self.size), 0)
            canvas.paste(image.resize(resized, interpolation), (left, top))
            tensors.append(torch.from_numpy(np.array(canvas)))
        image = tensors[0].permute(2, 0, 1).float() / 255
        return {
            "sample_id": row["sample_id"],
            "image": (image - self.mean) / self.std,
            "target": tensors[1].long(), "valid": tensors[2].bool(),
            "original_hw": torch.tensor((height, width)),
            "resized_hw": torch.tensor((resized[1], resized[0])),
            "padding_ltrb": torch.tensor((left, top, self.size - resized[0] - left,
                                         self.size - resized[1] - top)),
        }
