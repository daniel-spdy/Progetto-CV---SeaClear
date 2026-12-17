"""Prepara una copia isolata della pipeline finale, per Slano o Lokrum.

Slano e il collaudo obbligatorio. Lokrum richiede lo ZIP originale condiviso,
il registro di accesso e l'esito positivo ottenuto con gli stessi sorgenti.
Non viene aperto il pacchetto delle annotazioni di Lokrum.
"""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import zipfile

from prepare_lokrum_masks import verify_access, DEFAULT_ACCESS

ROOT = Path(__file__).resolve().parents[1]
ACCESS = ROOT / "Documenti/evidenze/daniel/giorno-11-accesso-inferenza-lokrum.json"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def verified_zip(path, expected):
    if sha256(path.read_bytes()) != expected:
        raise ValueError("ZIP diverso dalla consegna: " + str(path))
    with zipfile.ZipFile(path) as z:
        receipt = json.loads(z.read("receipt.json"))
        names = z.namelist()
        if z.testzip() is not None or len(names) != len(set(names)) or set(names) != set(receipt) | {"receipt.json"}:
            raise ValueError("Ricevuta o CRC non validi.")
        if any(PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts or "\\" in n or ":" in n for n in names):
            raise ValueError("Percorsi ZIP non portabili.")
        if any(sha256(z.read(n)) != h for n, h in receipt.items()):
            raise ValueError("File diverso dalla ricevuta.")
    return receipt


def prepare(workspace, split, validation=None, reference_run=None):
    workspace = Path(workspace).resolve()
    if workspace.exists() or not workspace.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    access, protocol = verify_access(DEFAULT_ACCESS)
    own_access = json.loads(ACCESS.read_text(encoding="utf-8"))
    if own_access["campaign_id"] != access["campaign_id"]:
        raise ValueError("Registro di Daniel per una campagna diversa.")
    subprocess.run([sys.executable, str(ROOT / "scripts/verify_freeze.py"), "--output", str(workspace.with_name(workspace.name + "-blocco.json"))], check=True)
    startup = ROOT / "outputs/colab/avvio-slano50-ABC.zip"
    startup_info = json.loads((ROOT / "Documenti/evidenze/daniel/giorno-11-avvio-slano-consegna.json").read_text())
    verified_zip(startup, startup_info["archive_sha256"])
    if split == "test":
        if validation is None:
            raise ValueError("Serve il collaudo Slano della stessa pipeline.")
        expected = json.loads((ROOT / "Documenti/evidenze/emilio/giorno-11-maschere-lokrum.json").read_text())["rgb_only_archive"]
        rgb_archive = ROOT / "outputs" / access["campaign_id"] / expected["name"]
        rgb_receipt = verified_zip(rgb_archive, expected["sha256"])
        if len(rgb_receipt) != 102 or any(n.endswith((".png", ".pt")) for n in rgb_receipt):
            raise ValueError("Lo ZIP di inferenza deve contenere soltanto RGB e metadati.")
        with zipfile.ZipFile(rgb_archive) as z:
            rgb_files = {"inputs/" + n: z.read(n) for n in z.namelist()}
    else:
        rgb_archive = startup
        with zipfile.ZipFile(startup) as z:
            rgb_files = {n: z.read(n) for n in z.namelist() if n.startswith("inputs/")}
    rows = list(csv.DictReader(io.StringIO(rgb_files["inputs/manifest.csv"].decode("utf-8-sig"), newline="")))
    canonical = ROOT / "manifests" / ("p12-cpu-v1-test.csv" if split == "test" else "p12-cpu-v1-sviluppo.csv")
    with canonical.open(encoding="utf-8-sig", newline="") as stream:
        expected_ids = [r["sample_id"] for r in csv.DictReader(stream) if r["split"] == split]
    if [r["sample_id"] for r in rows] != expected_ids or len(rows) != (100 if split == "test" else 50):
        raise ValueError("ID o ordine differenti dal manifest congelato.")
    workspace.mkdir(parents=True)
    for name, data in rgb_files.items():
        path = workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    with zipfile.ZipFile(startup) as z:
        for name in ("A_RAW.pt", "B_ENHANCED.pt", "C_SHARED.pt", "recipe.json", "config.json", "final_protocol.json", "freeze_registration.json"):
            path = workspace / "bundle" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(z.read("bundle/" + name))
    shutil.copy2(ACCESS, workspace / "bundle/daniel_access.json")
    shutil.copy2(DEFAULT_ACCESS, workspace / "bundle/emilio_access.json")
    if validation:
        shutil.copy2(validation, workspace / "bundle/pipeline_validation.json")
    runtime = ["src/seaclear/" + n for n in ("__init__.py", "model.py", "data.py", "enhancement.py", "evaluate.py", "predict.py", "shared_views.py", "inference.py", "campaign.py")]
    runtime += ["scripts/run_campaign.py", "scripts/compare_inference.py", "scripts/inference_session.py"]
    runtime += ["requirements-cpu.txt", "requirements-data.txt", "requirements-colab.txt", "requirements-enhancement.txt"]
    hashes = {}
    for name in runtime:
        path = workspace / "code" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, path)
        hashes[name] = sha256(path.read_bytes().replace(b"\r\n", b"\n"))
    save(workspace / "bundle/campaign_inputs.json", {"campaign_id": access["campaign_id"],
         "delivery_commit": access["delivery_commit"], "split": split, "scientific_device": "cpu",
         "sample_ids": expected_ids, "rgb_manifest_sha256": sha256(rgb_files["inputs/manifest.csv"]),
         "rgb_archive_sha256": sha256(rgb_archive.read_bytes()), "runtime_source_sha256_LF": hashes})
    save(workspace / "bundle/receipt.json", {p.name: sha256(p.read_bytes()) for p in (workspace / "bundle").iterdir() if p.name != "receipt.json"})
    notebook = ROOT / "notebooks/seaclear_lokrum.ipynb"
    if notebook.exists():
        (workspace / "code/notebooks").mkdir(parents=True, exist_ok=True)
        shutil.copy2(notebook, workspace / "code/notebooks" / notebook.name)
    if reference_run:
        from verify_campaign import write_references
        write_references(workspace, reference_run)
    return workspace


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("val", "test"), required=True)
    parser.add_argument("--validation", type=Path)
    parser.add_argument("--reference-run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(prepare(ROOT / args.output, args.split, args.validation, args.reference_run))
