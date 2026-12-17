"""Prepara una cartella portabile con soli migliori, RGB e riferimenti predetti.

Verifica gli archivi consegnati, ma non copia target, annotazioni, checkpoint
ultimo o inizializzazione. I primi quattro frame Slano preservano i batch
originali da due immagini per il confronto esatto sulla CPU di riferimento.
"""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def prepare(output, sample_count=4, notebook_path="notebooks/seaclear_inferenza.ipynb"):
    # Il giorno 11 riusa il contratto RGB su tutti i 50 Slano; il pilota resta invariato.
    if sample_count not in (4, 50):
        raise ValueError("Sono previsti quattro RGB di prova oppure tutti i cinquanta Slano.")
    output = Path(output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    cfg_path = ROOT / "configs/inference_development.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    data_zip = ROOT / cfg["development_archive"]
    if sha256(data_zip.read_bytes()) != cfg["development_archive_sha256"]:
        raise ValueError("Pacchetto di sviluppo diverso dall'originale.")
    output.mkdir(parents=True)
    input_rows = []
    with zipfile.ZipFile(data_zip) as archive:
        receipt = json.loads(archive.read("receipt.json"))
        manifest_bytes = archive.read("manifest.csv")
        if sha256(manifest_bytes) != receipt["manifest.csv"]:
            raise ValueError("Manifest di sviluppo non verificato.")
        rows = list(csv.DictReader(io.StringIO(manifest_bytes.decode("utf-8-sig"))))
        validation = [r for r in rows if r["site"] == "Slano" and r["split"] == "val"]
        if sample_count == 50 and len(validation) != 50:
            raise ValueError("Il pacchetto non contiene esattamente cinquanta Slano.")
        selected = validation[:sample_count]
        if len(selected) != sample_count:
            raise ValueError("Numero di RGB Slano diverso dalla prova richiesta.")
        for row in selected:
            raw = archive.read(row["path"])
            if sha256(raw) != receipt[row["path"]]:
                raise ValueError("RGB non verificato: " + row["sample_id"])
            path = Path("images") / (row["sample_id"] + ".jpg")
            dest = output / "inputs" / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
            input_rows.append({"sample_id": row["sample_id"], "path": path.as_posix(), "site": "Slano", "split": "val",
                               "sha256": sha256(raw), "source_url": row["source_url"], "license": row["license"]})
    with (output / "inputs/manifest.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(input_rows[0]))
        writer.writeheader()
        writer.writerows(input_rows)
    references = {}
    for tag, spec in cfg["models"].items():
        source = ROOT / spec["archive"]
        if sha256(source.read_bytes()) != spec["archive_sha256"]:
            raise ValueError("Archivio dei pesi diverso dalla consegna: " + tag)
        with zipfile.ZipFile(source) as archive:
            receipt = json.loads(archive.read("receipt.json"))
            if archive.testzip() is not None or len(archive.namelist()) != len(set(archive.namelist())):
                raise ValueError("Archivio corrotto o con nomi duplicati.")
            if not all(sha256(archive.read(n)) == h for n, h in receipt.items()):
                raise ValueError("Ricevuta dell'archivio non valida.")
            weights = archive.read("checkpoint_best.pt")
            if sha256(weights) != spec["checkpoint_sha256"]:
                raise ValueError("Migliore diverso dal checkpoint selezionato.")
            dest = output / "bundle" / (tag + ".pt")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(weights)
            report = json.loads(archive.read("report.json"))
            if tag == "C_SHARED":
                save(output / "bundle/recipe.json", report["config"]["enhancement_recipe"])
            for method in spec["methods"]:
                prefix = method + "/" if tag == "C_SHARED" else ""
                for row in input_rows:
                    sid = row["sample_id"]
                    name = prefix + "probabilities/" + sid + ".npy"
                    target = output / "references" / method / (sid + ".npy")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(name))
                    references[method + "/" + sid] = {"probability_sha256": receipt[name],
                        "mask_sha256": receipt[prefix + "masks/" + sid + ".png"], "threshold": spec["thresholds"][method]}
            if tag == "A_RAW":
                reference_versions = report["versions"]
    source_files = ["src/seaclear/" + n for n in ("__init__.py", "model.py", "data.py", "enhancement.py", "evaluate.py", "predict.py", "shared_views.py", "inference.py")]
    source_files += ["scripts/" + n for n in ("run_inference.py", "compare_inference.py", "inference_session.py")]
    source_files += ["configs/inference_development.json", "requirements-colab.txt", "requirements-enhancement.txt", "requirements-notebook.txt", "requirements-cpu.txt", "requirements-data.txt", "notebooks/seaclear_inferenza.ipynb"]
    if notebook_path != "notebooks/seaclear_inferenza.ipynb":
        source_files.append(notebook_path)
    for name in source_files:
        dest = output / "code" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dest)
    shutil.copy2(cfg_path, output / "bundle/config.json")
    save(output / "references/reference.json", {"files": references, "versions": reference_versions,
          "platform": "Windows", "methods": [m for spec in cfg["models"].values() for m in spec["methods"]]})
    save(output / "bundle/provenance.json", {"commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
         "development_archive_sha256": cfg["development_archive_sha256"], "development_manifest_sha256": sha256(manifest_bytes),
         "sample_ids": [r["sample_id"] for r in input_rows], "source_archives": cfg["models"],
         "ground_truth_copied": False, "initialization_copied": False, "training_state_copied": False})
    save(output / "bundle/receipt.json", {p.relative_to(output / "bundle").as_posix(): sha256(p.read_bytes()) for p in (output / "bundle").rglob("*") if p.is_file()})
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(prepare(ROOT / args.output))
