"""Verifica integrita, maschere, geometria e casi limite del pacchetto pilota."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from seaclear.data import PilotDataset, rasterize_groups, read_sample, relative_file


def run(root):
    receipt = json.loads((root / "receipt.json").read_text(encoding="utf-8"))
    for name, digest in receipt.items():
        if hashlib.sha256(relative_file(root, name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Hash non corrispondente: {name}")
    with (root / "manifest.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 20 and len({r["sample_id"] for r in rows}) == 20
    assert {r["group_id"] for r in rows if r["split"] == "train"}.isdisjoint(
        {r["group_id"] for r in rows if r["split"] == "val"})
    annotations = json.loads((root / "data/annotations.json").read_text(encoding="utf-8"))
    assert {im["id"] for im in annotations["images"]} == {int(r["source_image_id"]) for r in rows}
    assert all(a["image_id"] in {im["id"] for im in annotations["images"]}
               for a in annotations["annotations"])
    empty_targets, conflicts = [], []
    for row in rows:
        rgb, images = read_sample(root, row)
        masks = {k: np.asarray(v).astype(bool) for k, v in images.items()}
        negative = masks["bio"] | masks["robot"]
        expected = (masks["target"] | negative) & ~(masks["target"] & negative)
        assert np.array_equal(masks["valid"], expected)
        with Image.open(relative_file(root, row["conflict_path"])) as image:
            conflict = np.asarray(image)
        assert conflict.shape == masks["valid"].shape and np.isin(conflict, (0, 1)).all()
        assert np.array_equal(conflict.astype(bool), masks["target"] & negative)
        if not masks["target"].any():
            empty_targets.append(row["sample_id"])
        if conflict.any():
            conflicts.append(row["sample_id"])
    # Due quadrati 4x4 traslati di un pixel hanno 9 pixel comuni.
    case = [
        {"category_id": 1, "segmentation": [[1, 1, 5, 1, 5, 5, 1, 5]]},
        {"category_id": 2, "segmentation": [[2, 2, 6, 2, 6, 6, 2, 6]]},
    ]
    m = rasterize_groups(case, {1: "debris", 2: "bio"}, 8, 8)
    assert m["target"].sum() == 16 and m["bio"].sum() == 16
    assert m["conflict"].sum() == 9 and m["valid"].sum() == 14
    assert m["valid"][0, 0] == 0 and m["valid"][3, 3] == 0
    assert not rasterize_groups([], {}, 8, 8)["valid"].any()
    negative_only = rasterize_groups([case[1]], {2: "robot"}, 8, 8)
    assert negative_only["target"].sum() == 0 and negative_only["valid"].sum() == 16
    checks = {}
    for split in ("train", "val"):
        loader = PilotDataset(root / "manifest.csv", split=split)
        for sample in loader:
            assert sample["image"].shape == (3, 256, 256)
            assert sample["image"].dtype == np.float32 and np.isfinite(sample["image"]).all()
            assert sample["target"].dtype == np.int64 and sample["valid"].dtype == bool
            left, top, right, bottom = sample["padding_ltrb"]
            support = np.zeros((256, 256), dtype=bool)
            support[top:256 - bottom, left:256 - right] = True
            assert not sample["valid"][~support].any() and sample["valid"].any()
        checks[split] = len(loader)
    try:
        relative_file(root, "../fuori-pacchetto.png")
    except ValueError:
        pass
    else:
        raise AssertionError("Percorso esterno accettato.")
    return {"status": "PASSED", "receipt_files_verified": len(receipt), "counts": checks,
            "empty_debris_targets": empty_targets, "samples_with_conflicts": conflicts,
            "manual_rasterization_case": "16+16 pixel, 9 conflitti esclusi, 14 pixel validi",
            "geometry_256_and_padding_verified": True, "external_path_rejected": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = run(args.root.resolve())
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
