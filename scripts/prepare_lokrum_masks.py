"""Materializza il test congelato dopo il controllo Slano e la registrazione di accesso."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

import numpy as np
from PIL import Image

from prepare_day4_development import (
    EVIDENCE, FIELDS, ROOT, SELECTION, checked_manifests, originals, write_sample,
)
from prepare_pilot import save_csv, sha256
from seaclear.data import VALIDITY_POLICY, read_sample, relative_file
from select_day3_sample import check_source


PROTOCOL = ROOT / "configs/final_protocol.json"
REGISTRATION = ROOT / "Documenti/evidenze/daniel/giorno-11-registrazione-congelamento.json"
DEFAULT_ACCESS = EVIDENCE / "giorno-11-accesso-lokrum.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def verify_access(access_path):
    access = load(access_path)
    config = load(PROTOCOL)
    registration = load(REGISTRATION)
    check_source(PROTOCOL, registration["protocol_sha256_LF"], normalize_newlines=True)
    if (access["status"] != "REGISTERED_FOR_DAY11_MASK_PREPARATION"
            or access["freeze_id"] != config["freeze_id"]
            or access["campaign_id"] != config["freeze_id"] + "-lokrum"
            or access["delivery_commit"] != registration["delivery_commit"]
            or access["protocol_sha256_LF"] != registration["protocol_sha256_LF"]
            or access["test_manifest_sha256"] != config["data"]["canonical_manifest_sha256"]["p12-cpu-v1-test.csv"]):
        raise ValueError("Accesso per il giorno 11 assente o diverso dal congelamento.")
    support = relative_file(ROOT, access["clean_slano_evidence"])
    check_source(support, access["clean_slano_evidence_sha256"], normalize_newlines=True)
    verified = load(support)
    if (verified["status"] != "PASSED" or verified["slano_images"] != config["data"]["split_counts"]["val"]
            or verified["delivery_commit"] != access["delivery_commit"]
            or verified["device"] != config["proposed_official_inference_device"]
            or not verified["five_metrics_and_ten_domain_size_tables_match"]
            or not verified["registered_lock_verified"]):
        raise ValueError("Serve il riscontro completo su Slano.")
    return access, config


def verify_masks(package, entry):
    rgb, images = read_sample(package, entry)
    masks = {k: np.asarray(v, dtype=bool) for k, v in images.items()}
    negative = masks["bio"] | masks["robot"]
    conflict = masks["target"] & negative
    expected_valid = (masks["target"] | negative) & ~conflict
    with Image.open(package / entry["conflict_path"]) as image:
        if (image.mode != "L" or image.size != rgb.size
                or not np.array_equal(np.asarray(image), conflict)
                or not np.array_equal(masks["valid"], expected_valid)):
            raise ValueError(f"Maschere di validità incoerenti per {entry['sample_id']}.")


def build_package(dataset, package, test, source_hash, taxonomy_path, taxonomy_hash):
    source = dataset / "dataset.json"
    check_source(source, source_hash)
    taxonomy_bytes = check_source(taxonomy_path, taxonomy_hash, normalize_newlines=True)
    taxonomy = json.loads(taxonomy_bytes)
    coco = load(source)
    mapping = {c["id"]: c["p12_group"] for c in taxonomy["categories"]}
    categories = {c["id"]: c["name"] for c in coco["categories"]}
    if categories != {c["id"]: c["name"] for c in taxonomy["categories"]}:
        raise ValueError("Tassonomia diversa dalla fonte COCO.")
    ids = {int(r["source_image_id"]) for r in test}
    images = {im["id"]: im for im in coco["images"] if im["id"] in ids}
    if set(images) != ids:
        raise ValueError("Record immagine mancanti nel COCO originale.")
    annotations = defaultdict(list)
    for ann in coco["annotations"]:
        if ann["image_id"] in ids:
            annotations[ann["image_id"]].append(ann)
    (package / "data/test").mkdir(parents=True)
    entries, rgb_rows = [], []
    for row in test:
        image_id = int(row["source_image_id"])
        entry, _ = write_sample(package, dataset, row, images[image_id], annotations[image_id], mapping, categories)
        verify_masks(package, entry)
        digest = sha256(package / entry["path"])
        if digest != sha256(originals(dataset, row)):
            raise ValueError(f"Copia RGB differente dall'originale: {entry['sample_id']}.")
        entries.append(entry)
        rgb_rows.append({"sample_id": entry["sample_id"], "path": entry["path"], "site": entry["site"],
                         "split": entry["split"], "sha256": digest,
                         "source_url": entry["source_url"], "license": entry["license"]})
    save_csv(package / "manifest.csv", entries)
    save_csv(package / "manifest-rgb.csv", rgb_rows)
    (package / "taxonomy.json").write_bytes(taxonomy_bytes)
    save(package / "data/annotations.json",
         {"images": [images[int(r["source_image_id"])] for r in entries],
          "annotations": [ann for row in entries for ann in annotations[int(row["source_image_id"])]],
          "categories": coco["categories"]})
    (package / "ATTRIBUZIONE.txt").write_text(
        "SeaClear Marine Debris Detection & Segmentation Dataset, 2024.\n"
        "Antun Duras, Athina Ilioudi, Ben Wolf, Ivana Palunko, Bart De Schutter.\n"
        "Fonte: https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1\n"
        "Licenza: https://creativecommons.org/licenses/by/4.0/\n"
        "Nella consegna di valutazione: annotazioni filtrate e maschere derivate.\n",
        encoding="utf-8", newline="\n")
    return entries


def zip_verified(output, files):
    receipt = {name: sha256(path) for name, path in sorted(files.items())}
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, path in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        info = zipfile.ZipInfo("receipt.json", date_time=(1980, 1, 1, 0, 0, 0))
        archive.writestr(info, json.dumps(receipt, indent=2) + "\n", compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != set(receipt) | {"receipt.json"}:
            raise ValueError("Archivio incompleto o corrotto.")
        if any(hashlib.sha256(archive.read(name)).hexdigest() != h for name, h in receipt.items()):
            raise ValueError("File archiviato diverso dalla ricevuta.")
    digest = sha256(output)
    output.with_suffix(".zip.sha256").write_text(f"{digest}  {output.name}\n", encoding="ascii", newline="\n")
    return {"name": output.name, "sha256": digest, "bytes": output.stat().st_size,
            "receipt_files": len(receipt)}


def run(dataset, access_path, output):
    dataset, output = dataset.resolve(), output.resolve()
    if (output.exists() or not output.is_relative_to((ROOT / "outputs").resolve())
            or output.is_relative_to(dataset)):
        raise ValueError("Scegliere una destinazione nuova dentro outputs/.")
    access, config = verify_access(access_path)
    freeze = config["data"]["canonical_manifest_sha256"]
    for name, digest in freeze.items():
        check_source(ROOT / "manifests" / name, digest)
    selection = load(SELECTION)
    _, test, _ = checked_manifests(selection, load(ROOT / "configs/baseline_ab_cpu.json"))
    dataset_version = f"local-coco-sha256:{selection['source_json_sha256']}"
    if (len(test) != config["data"]["split_counts"]["test"]
            or any((r["site"], r["split"], r["validity_policy"], r["dataset_version"])
                   != ("Lokrum", "test", VALIDITY_POLICY, dataset_version) for r in test)):
        raise ValueError("Campione diverso dal test approvato.")
    taxonomy_path = EVIDENCE / "giorno-01-tassonomia.json"
    with TemporaryDirectory(prefix="lokrum-", dir=ROOT / "outputs") as scratch:
        stage = Path(scratch) / "risultati"
        package = stage / "pacchetto"
        entries = build_package(dataset, package, test, selection["source_json_sha256"],
                                taxonomy_path, selection["taxonomy_lf_sha256"])
        rgb = {r["path"]: package / r["path"] for r in entries}
        rgb.update({"manifest.csv": package / "manifest-rgb.csv", "ATTRIBUZIONE.txt": package / "ATTRIBUZIONE.txt"})
        full = {p.relative_to(package).as_posix(): p for p in package.rglob("*") if p.is_file()}
        full_archive = zip_verified(stage / "pacchetto-lokrum-valutazione.zip", full)
        rgb_archive = zip_verified(stage / "ingressi-rgb-lokrum.zip", rgb)
        save(package / "receipt.json", {n: sha256(p) for n, p in sorted(full.items())})
        report = {"status": "PASSED", "campaign_id": access["campaign_id"], "delivery_commit": access["delivery_commit"],
                  "access_log_sha256": sha256(access_path), "test_manifest_sha256": freeze["p12-cpu-v1-test.csv"],
                  "source_annotations_sha256": selection["source_json_sha256"], "images": len(entries),
                  "masks_verified": len(entries) * len(FIELDS), "groups": list(FIELDS),
                  "validity_policy": VALIDITY_POLICY, "script_sha256": sha256(Path(__file__)),
                  "evaluation_archive": full_archive, "rgb_only_archive": rgb_archive,
                  "generated_test_predictions": 0, "test_metrics_computed": False, "optimizer_updates": 0}
        save(stage / "rapporto.json", report)
        stage.rename(output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, default=ROOT / "Seaclear Marine Debris Dataset")
    parser.add_argument("--access-log", type=Path, default=DEFAULT_ACCESS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.dataset_root, args.access_log, args.output)
