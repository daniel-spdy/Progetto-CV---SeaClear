"""Verifica consegna, pesi e ricalcolo Slano del giorno 14 senza inferenza.

Prima eseguire evaluate_slano_replay.py nella destinazione indicata nella
guida del giorno 14. Gli ZIP Colab devono essere presenti o ricomposti con
colab_archive_parts.py; tutte le verifiche restano locali e non montano Drive.
"""

import argparse
import csv
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "Documenti/evidenze"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def verify_archive(path, protocol):
    parts = load(Path(str(path) + ".parts.json"))
    joined = hashlib.sha256()
    for spec in parts["parts"]:
        part = path.parent / spec["name"]
        require(part.stat().st_size == spec["bytes"] and sha(part) == spec["sha256"], f"Parte diversa: {part.name}")
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", "--", part.relative_to(ROOT).as_posix()],
                                 cwd=ROOT, capture_output=True)
        require(tracked.returncode == 0, f"Parte non condivisa in Git: {part.name}")
        with part.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                joined.update(chunk)
    expected = parts["archive_sha256"]
    require(joined.hexdigest() == expected, "Concatenazione delle parti diversa dall'originale")
    require(path.stat().st_size == parts["archive_bytes"] and sha(path) == expected, "ZIP diverso dalle parti")
    require(Path(str(path) + ".sha256").read_text(encoding="utf-8").split()[0] == expected, "File SHA incoerente")
    with zipfile.ZipFile(path) as archive:
        require(archive.testzip() is None, "CRC ZIP non valido")
        receipt = json.loads(archive.read("receipt.json"))
        for name, expected_file in receipt.items():
            require(hashlib.sha256(archive.read(name)).hexdigest() == expected_file, f"Ricevuta diversa: {name}")
        persisted = {}
        if "persistence.json" in archive.namelist():
            persisted = json.loads(archive.read("persistence.json"))
            require(set(archive.namelist()) == set(persisted) | {"persistence.json"}, "Inventario persistente diverso")
            for name, expected_file in persisted.items():
                require(hashlib.sha256(archive.read(name)).hexdigest() == expected_file, f"File persistente diverso: {name}")
        weights = {}
        for method, spec in protocol["checkpoints"].items():
            # Il controllo legge i byte, senza deserializzare o eseguire i pesi.
            name = f"bundle/{method}.pt"
            actual = hashlib.sha256(archive.read(name)).hexdigest()
            require(actual == spec["checkpoint_best_sha256"], f"Pesi diversi: {method}")
            weights[method] = actual
    return {"archive": path.relative_to(ROOT).as_posix(), "sha256": expected,
            "parts_tracked_and_verified": len(parts["parts"]),
            "receipt_files_verified": len(receipt), "persistent_files_verified": len(persisted),
            "checkpoint_sha256": weights}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics-report", type=Path, default=Path("outputs/giorno-14-slano-ricalcolo/report.json"))
    args = parser.parse_args()
    protocol = load(ROOT / "configs/final_protocol.json")
    # La nuova nota di Emilio aggiunge interpretazioni, senza cambiare gli
    # artefatti della campagna o i file scientifici congelati.
    verification = load(EVIDENCE / "emilio/giorno-12-lokrum/verifica.json")
    for name, expected in verification["artifact_sha256"].items():
        data = (EVIDENCE / "emilio/giorno-12-lokrum" / name).read_bytes()
        if name.endswith((".csv", ".json")):
            data = data.replace(b"\r\n", b"\n")
        require(hashlib.sha256(data).hexdigest() == expected, f"Artefatto cambiato: {name}")
    for name, expected in protocol["source_sha256_LF"].items():
        require(hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected,
                f"File congelato cambiato: {name}")
    frames = [r for r in rows(EVIDENCE / "emilio/giorno-12-lokrum/per-immagine.csv") if r["method"] == "A_RAW"]
    only_positive = sum(int(r["fp"]) + int(r["tn"]) == 0 for r in frames)
    only_negative = sum(int(r["tp"]) + int(r["fn"]) == 0 for r in frames)
    require(len(frames) == 100 and (only_positive, only_negative) == (45, 6), "Composizione dei frame diversa")
    cameras = {}
    for camera in sorted({r["camera"] for r in frames}):
        selected = [r for r in frames if r["camera"] == camera]
        cameras[camera] = {"images": len(selected),
            "frames_with_bio": sum(int(r["bio_support"]) > 0 for r in selected),
            "frames_with_robot": sum(int(r["robot_support"]) > 0 for r in selected),
            "robot_pixels": sum(int(r["robot_support"]) for r in selected)}
    require([(r["images"], r["frames_with_bio"], r["frames_with_robot"]) for r in cameras.values()]
            == [(57, 6, 50), (7, 4, 0), (36, 0, 0)], "Supporti per telecamera diversi dalla nota")
    metric_path = ROOT / args.metrics_report
    metric = load(metric_path)
    require(metric["status"] == "PASSED" and metric["images"] == 50 and len(metric["methods"]) == 5,
            "Ricalcolo completo delle cinque uscite mancante")
    require(metric["size_bands_reproduced_on_Bistrina"] and metric["lokrum_images_used"] == 0,
            "Ambito del ricalcolo non valido")
    require(all(row["metrics_match_original_delivery"] for row in metric["methods"].values()), "Metriche diverse")
    archives = [verify_archive(ROOT / name, protocol) for name in (
        "outputs/colab/avvio-lokrum-ABC.zip",
        "outputs/colab/lokrum-replay-20261217T132412Z-d0769a5b.zip")]
    cloud = load(EVIDENCE / "daniel/giorno-11-lokrum-colab-verifica.json")
    require(archives[1]["sha256"] == cloud["archive_sha256"] and cloud["session"]["colab_execution_verified"],
            "Sessione persistente diversa dall'esecuzione Colab verificata")
    require(archives[1]["persistent_files_verified"] == cloud["receipt_files_verified"], "Ricevuta persistente incompleta")
    output = EVIDENCE / "daniel/giorno-14"
    output.mkdir(exist_ok=True)
    # Si conserva una copia esatta del rapporto del valutatore per Emilio;
    # gli export intermedi restano nella destinazione locale outputs/.
    (output / "ricalcolo-slano.json").write_bytes(metric_path.read_bytes())
    result = {"status": "PASSED", "responsabile": "Daniel Spedicato",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": platform.python_version(),
        "versions": {name: importlib.metadata.version(name) for name in ("torch", "torchvision", "numpy", "Pillow", "pycocotools")},
        "emilio_review": {"positive_only_frames": only_positive, "negative_only_frames": only_negative,
                          "mixed_frames": 100 - only_positive - only_negative, "cameras": cameras},
        "archives": archives, "metric_report_sha256": sha(metric_path),
        "metric_report_path": args.metrics_report.as_posix(),
        "local_persistent_archive_verified": True, "new_drive_mount_performed": False,
        "new_inference": False, "new_training": False,
        "source_sha256": {name: sha(ROOT / name) for name in (
            "scripts/check_day14_delivery.py", "scripts/evaluate_slano_replay.py",
            "Documenti/evidenze/emilio/giorno-13-errori-e-limiti.md",
            "Documenti/evidenze/daniel/giorno-14-metodo-ed-esperimenti.md")}}
    (output / "verifica.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PASSED: {output.relative_to(ROOT).as_posix()}/verifica.json")


if __name__ == "__main__":
    main()
