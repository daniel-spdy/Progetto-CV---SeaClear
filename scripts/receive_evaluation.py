"""Riceve il pacchetto Lokrum originale di Emilio senza generare nuovi dati.

Verifica archivio, checksum, ricevuta e percorsi prima dell'estrazione.
Una destinazione già presente viene solo ricontrollata, senza sovrascrivere.
Il ricalcolo delle metriche resta affidato al valutatore condiviso.
Con --results confronta un ricalcolo già prodotto con gli originali.
"""

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
from datetime import datetime, timezone
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "outputs/p12-cpu-v1-final-v1-lokrum"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, help="Risultati già ricalcolati dal valutatore di Emilio")
    args = parser.parse_args()
    evidence = ROOT / "Documenti/evidenze"
    expected = json.loads((evidence / "emilio/giorno-11-maschere-lokrum.json").read_text(encoding="utf-8"))["evaluation_archive"]
    archive_path = PACKAGE / expected["name"]
    checksum = Path(str(archive_path) + ".sha256")
    actual = digest(archive_path)
    require(archive_path.stat().st_size == expected["bytes"], "Dimensione ZIP diversa dalla consegna")
    require(actual == expected["sha256"] == checksum.read_text(encoding="utf-8-sig").split()[0], "SHA-256 diverso dalla consegna")
    destination = (PACKAGE / "pacchetto").resolve()
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Nomi duplicati nello ZIP")
        require(archive.testzip() is None, "CRC ZIP non valido")
        receipt = json.loads(archive.read("receipt.json"))
        require(len(receipt) == expected["receipt_files"] and set(names) == set(receipt) | {"receipt.json"},
                "Ricevuta incompleta o file aggiuntivi")
        for info in archive.infolist():
            name = info.filename
            target = (destination / name).resolve()
            require(target.is_relative_to(destination) and "\\" not in name, "Percorso esterno al pacchetto")
            require((info.external_attr >> 16) & 0o170000 != 0o120000, "Link simbolico nello ZIP")
            if name in receipt:
                require(hashlib.sha256(archive.read(name)).hexdigest() == receipt[name], f"Impronta interna diversa: {name}")
        if destination.exists():
            # Un pacchetto già estratto è accettato soltanto se coincide con
            # tutti i file originali. Non si correggono o rigenerano maschere.
            require({p.relative_to(destination).as_posix() for p in destination.rglob("*") if p.is_file()} == set(names),
                    "Destinazione esistente diversa dal pacchetto")
        else:
            destination.mkdir()
            archive.extractall(destination)
        for name in names:
            path = destination / name
            require(not path.is_symlink() and digest(path) == hashlib.sha256(archive.read(name)).hexdigest(),
                    f"File estratto diverso: {name}")
    with (destination / "manifest.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == len({row["sample_id"] for row in rows}) == 100, "Manifest senza i 100 ID univoci")
    require(all(row["site"] == "Lokrum" and row["split"] == "test" for row in rows), "Sito o split inattesi")
    result = {"status": "PASSED", "responsabile": "Daniel Spedicato",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
        "git_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "archive": archive_path.relative_to(ROOT).as_posix(), "archive_sha256": actual,
        "archive_bytes": archive_path.stat().st_size, "crc_passed": True,
        "receipt_files_verified": len(receipt), "extracted_files_verified": len(names),
        "destination": destination.relative_to(ROOT).as_posix(), "images": len(rows),
        "manifest_sha256": digest(destination / "manifest.csv"),
        "rgb_manifest_sha256": digest(destination / "manifest-rgb.csv"),
        "new_inference": False, "new_training": False,
        "script_sha256_LF": hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()}
    result["versions"] = {}
    for name in ("numpy", "Pillow", "pycocotools"):
        # La sola ricezione usa la libreria standard anche se l'ambiente
        # di valutazione non è stato ancora predisposto sul nuovo computer.
        try:
            result["versions"][name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result["versions"][name] = None
    result["archive_and_checksum_tracked"] = all(subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", path.relative_to(ROOT).as_posix()],
        cwd=ROOT, capture_output=True).returncode == 0 for path in (archive_path, checksum))
    if args.results is not None:
        recalculated = ROOT / args.results
        original = evidence / "emilio/giorno-12-lokrum"
        exact_names = ("globali.csv", "domini.csv", "dimensioni.csv", "per-immagine.csv", "q3-curve.csv", "galleria.jpg")
        byte_identical = []
        for name in exact_names:
            old_bytes, new_bytes = ((base / name).read_bytes() for base in (original, recalculated))
            if old_bytes == new_bytes:
                byte_identical.append(name)
            # Git può cambiare i terminatori di riga dei CSV al checkout.
            # La normalizzazione prevista dal contratto non cambia i valori.
            comparable = lambda value: value.replace(b"\r\n", b"\n") if name.endswith(".csv") else value
            require(comparable(old_bytes) == comparable(new_bytes), f"Risultato diverso: {name}")
        read_rows = lambda path: list(csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()))
        first, second = (read_rows(path / "q3-sintesi.csv") for path in (original, recalculated))
        require(len(first) == len(second) == 4, "Sintesi Q3 incompleta")
        differences = []
        # Le sole AP sono riduzioni in virgola mobile. Conteggi, soglie,
        # curve e altri indicatori devono invece coincidere senza tolleranza.
        tolerance = 8 * sys.float_info.epsilon
        for old, new in zip(first, second):
            require(old.keys() == new.keys(), "Colonne Q3 diverse")
            for key, value in old.items():
                if value != new[key]:
                    require(key == "average_precision" and math.isclose(float(value), float(new[key]), rel_tol=0, abs_tol=tolerance),
                            f"Differenza sostanziale Q3: {old['indicator']}/{key}")
                    differences.append({"indicator": old["indicator"], "field": key, "reference": value,
                                        "recalculated": new[key], "absolute_difference": abs(float(value) - float(new[key]))})
        old_report, new_report = (json.loads((path / "rapporto.json").read_text(encoding="utf-8")) for path in (original, recalculated))
        evaluator = (ROOT / "scripts/evaluate_final_campaign.py").read_bytes()
        source_lf = hashlib.sha256(evaluator.replace(b"\r\n", b"\n")).hexdigest()
        require(old_report["evaluation_script_sha256"] == source_lf and new_report["evaluation_script_sha256"] == hashlib.sha256(evaluator).hexdigest(),
                "Impronta del valutatore diversa anche normalizzando i terminatori")
        require({k: v for k, v in old_report.items() if k != "evaluation_script_sha256"}
                == {k: v for k, v in new_report.items() if k != "evaluation_script_sha256"}, "Rapporto con altre differenze")
        files = (*exact_names, "q3-sintesi.csv", "rapporto.json")
        result["recalculation"] = {"status": "PASSED", "directory": args.results.as_posix(),
            "byte_identical_artifacts": byte_identical,
            "identical_after_text_newline_normalization": list(exact_names),
            "q3_average_precision_differences": differences,
            "q3_average_precision_absolute_tolerance": tolerance,
            "report_only_difference": "evaluation_script_sha256: CRLF locale rispetto a LF del riferimento",
            "normalized_evaluator_sha256": source_lf,
            "artifact_sha256": {name: digest(recalculated / name) for name in files}}
    output = evidence / "daniel/giorno-15-ricezione-valutazione.json"
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PASSED: {output.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
