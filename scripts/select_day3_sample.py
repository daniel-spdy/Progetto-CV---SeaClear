"""Congela i manifest P12 del recupero CPU a partire dall'inventario verificato."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = Path("Seaclear Marine Debris Dataset")
LABEL_FILE = DATA_ROOT / "dataset.json"
EVIDENCE = ROOT / "Documenti/evidenze/emilio"
INVENTORY = EVIDENCE / "giorno-01-associazione-immagini.csv"
TAXONOMY = EVIDENCE / "giorno-01-tassonomia.json"
PILOT_CONFIG = ROOT / "configs/pilot_day2.json"
SITES = {"train": "Bistrina", "val": "Slano", "test": "Lokrum"}
SOURCE_URL = "https://data.4tu.nl/datasets/4f1dff25-e157-4399-a5d4-478055461689"
VALIDITY_POLICY = "annotated_only_exclude_cross_group_overlap_v1"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def check_source(path, expected, *, normalize_newlines=False):
    data = path.read_bytes()
    if normalize_newlines:
        data = data.replace(b"\r\n", b"\n")
    if sha256(data) != expected:
        raise ValueError(f"Sorgente diversa da quella fissata: {path.name}")
    return data


def camera_quotas(sizes, target):
    """Distribuisce il campione in proporzione, assegnando i resti maggiori."""
    total = sum(sizes.values())
    if not sizes or any(n <= 0 for n in sizes.values()) or not 0 < target <= total:
        raise ValueError("Disponibilità insufficiente per il campione richiesto.")
    quotas = {camera: target * count // total for camera, count in sizes.items()}
    priority = sorted(sizes, key=lambda camera: (-(target * sizes[camera] % total), camera))
    for camera in priority[:target - sum(quotas.values())]:
        quotas[camera] += 1
    return quotas


def load_candidates(images, pilot_ids, exclude_pilot):
    by_split = {split: defaultdict(list) for split in SITES}
    seen = set()
    with INVENTORY.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            split = row["planned_split"]
            if split not in SITES:
                continue
            image_id = int(row["source_image_id"])
            path = Path(row["path"])
            image = images[image_id]
            if (image_id in seen or row["sample_id"] != f"seaclear_{image_id:05d}"
                    or row["annotation_record_matches"] != "1" or row["site"] != SITES[split]
                    or path.parts != (row["site"], row["camera"], image["file_name"])):
                raise ValueError(f"Associazione COCO, sito o camera incoerente: {row['path']}")
            seen.add(image_id)
            if image_id in pilot_ids:
                if split == "test":
                    raise ValueError("Un ID del pilota compare nel test.")
                if exclude_pilot:
                    continue
            source = ROOT / DATA_ROOT / path
            if (not source.resolve().is_relative_to((ROOT / DATA_ROOT).resolve())
                    or not source.is_file() or source.stat().st_size == 0):
                raise ValueError(f"JPEG assente, vuoto o esterno al dataset: {row['path']}")
            by_split[split][row["camera"]].append(row)
    return by_split


def manifest_row(row, config):
    split = row["planned_split"]
    sample_id = row["sample_id"]
    # I percorsi delle maschere indicano dove verranno scritte nelle fasi previste.
    prefix = f"outputs/maschere-{config['selection_id']}/{split}/{sample_id}"
    return {
        "sample_id": sample_id, "path": (DATA_ROOT / row["path"]).as_posix(),
        "group_id": row["site"], "split": split, "source_url": SOURCE_URL,
        "license": "CC-BY-4.0", "label_path": LABEL_FILE.as_posix(),
        "site": row["site"], "camera": row["camera"], "source_image_id": row["source_image_id"],
        "dataset_version": f"local-coco-sha256:{config['source_json_sha256']}",
        "mask_path": f"{prefix}_target.png", "valid_path": f"{prefix}_valid.png",
        "bio_path": f"{prefix}_bio.png", "robot_path": f"{prefix}_robot.png",
        "conflict_path": f"{prefix}_conflict.png", "validity_policy": config["validity_policy"],
        "group_basis": "sito_conservativo", "acquisition_hint": (
            row["group_id_candidate"] if split != "test" and row["group_id_candidate"] != row["site"] else ""
        ),
    }


def save_manifest(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return sha256(path.read_bytes())


def run(config_path, output):
    config = json.loads(config_path.read_bytes())
    if config["sites"] != SITES or config["validity_policy"] != VALIDITY_POLICY:
        raise ValueError("Siti o regola di validità diversi dal protocollo.")
    if config["size"] != 256 or not config["freeze_encoder"]:
        raise ValueError("Il recupero CPU richiede 256 px e encoder congelato.")
    if output.exists() or output.is_relative_to((ROOT / DATA_ROOT).resolve()):
        raise ValueError("Usare una cartella nuova, esterna al dataset originale.")

    check_source(INVENTORY, config["inventory_lf_sha256"], normalize_newlines=True)
    check_source(TAXONOMY, config["taxonomy_lf_sha256"], normalize_newlines=True)
    source = json.loads(check_source(ROOT / LABEL_FILE, config["source_json_sha256"]))
    images = {image["id"]: image for image in source["images"]}
    pilot = json.loads(check_source(PILOT_CONFIG, config["pilot_config_lf_sha256"], normalize_newlines=True))
    pilot_ids = set(pilot["source_image_ids"])
    candidates = load_candidates(images, pilot_ids, config["exclude_pilot_from_development"])

    selected, available, quotas = {}, {}, {}
    for split, cameras in candidates.items():
        available[split] = {camera: len(rows) for camera, rows in sorted(cameras.items())}
        quotas[split] = camera_quotas(available[split], config["counts"][split])
        selected[split] = []
        for camera in sorted(cameras):
            # La graduatoria dipende soltanto da seed, split e ID amministrativo.
            rows = sorted(cameras[camera], key=lambda row: (
                sha256(f"{config['seed']}:{split}:{row['sample_id']}".encode()), row["sample_id"]
            ))
            selected[split].extend(manifest_row(row, config) for row in rows[:quotas[split][camera]])
        selected[split].sort(key=lambda row: row["sample_id"])

    hashes = defaultdict(list)
    for rows in selected.values():
        for row in rows:
            # Anche per Lokrum è un controllo di contaminazione sui byte compressi.
            fingerprint = sha256((ROOT / row["path"]).read_bytes())
            hashes[fingerprint].append((row["split"], row["sample_id"]))
    duplicates = [entries for entries in hashes.values() if len(entries) > 1]
    cross_split = [entries for entries in duplicates if len({split for split, _ in entries}) > 1]
    if cross_split:
        raise ValueError(f"JPEG identici tra split, risolvere prima del congelamento: {cross_split}")

    output.mkdir(parents=True, exist_ok=False)
    manifest_paths = {
        "sviluppo": output / f"{config['selection_id']}-sviluppo.csv",
        "test": output / f"{config['selection_id']}-test.csv",
    }
    manifest_hashes = {
        "sviluppo": save_manifest(manifest_paths["sviluppo"], selected["train"] + selected["val"]),
        "test": save_manifest(manifest_paths["test"], selected["test"]),
    }
    sha_lines = "".join(f"{digest}  {manifest_paths[key].name}\n"
                        for key, digest in manifest_hashes.items())
    (output / f"{config['selection_id']}.sha256").write_text(sha_lines, encoding="utf-8", newline="\n")
    report = {
        "selection_id": config["selection_id"], "seed": config["seed"],
        "config_sha256_lf": sha256(config_path.read_bytes().replace(b"\r\n", b"\n")),
        "available_by_camera_after_pilot_exclusion": available, "selected_by_camera": quotas,
        "selected_counts": {split: len(rows) for split, rows in selected.items()},
        "development_pilot_overlap": len(pilot_ids & {
            int(row["source_image_id"]) for split in ("train", "val") for row in selected[split]
        }),
        "groups": dict(Counter(row["group_id"] for rows in selected.values() for row in rows)),
        "training_gate_group_reserved": False, "validity_policy": config["validity_policy"],
        "exact_jpeg_duplicate_groups_within_split": duplicates, "exact_jpeg_duplicates_across_splits": 0,
        "test_decoded_images": 0, "test_annotations_used_for_selection": 0,
        "manifest_sha256": {manifest_paths[key].name: digest for key, digest in manifest_hashes.items()},
    }
    (output / "selezione.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/day3_cpu_sample.json")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/giorno-03-manifest")
    args = parser.parse_args()
    run(args.config.resolve(), args.output.resolve())
