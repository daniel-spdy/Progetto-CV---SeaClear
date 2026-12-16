"""Persistenza e ripartenza del notebook di inferenza, su disco o Google Drive.

Questo modulo usa solo la libreria standard. Una sessione salvata contiene
anche codice, pesi, soli RGB e riferimenti predetti: non richiede il repository
o le cartelle di training per una nuova esecuzione.
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import zipfile


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_session(source):
    source = Path(source).resolve()
    receipt = json.loads((source / "persistence.json").read_text(encoding="utf-8"))
    for name, digest in receipt.items():
        path = (source / name).resolve()
        if not path.is_relative_to(source) or sha256(path) != digest:
            raise ValueError("Sessione persistente alterata: " + name)
    return receipt


def restore_session(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    verify_session(source)
    if destination.exists():
        raise ValueError("Ripartire in una cartella nuova.")
    destination.mkdir(parents=True)
    for name in ("code", "bundle", "inputs", "references"):
        shutil.copytree(source / name, destination / name)
    return destination


def persist_session(workspace, persistent_root, run_id, in_colab):
    workspace, persistent_root = Path(workspace).resolve(), Path(persistent_root).resolve()
    if persistent_root == workspace or persistent_root.is_relative_to(workspace):
        raise ValueError("La destinazione persistente deve essere esterna alla sessione di lavoro.")
    output = workspace / "predictions"
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    comparison = json.loads((output / "comparison.json").read_text(encoding="utf-8"))
    if report["status"] != "PASSED" or comparison["status"] != "PASSED":
        raise ValueError("Non salvare come verificata una sessione incompleta.")
    session = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
               "run_id": run_id, "device": report["device"], "gpu_name": report["gpu_name"],
               "comparison_mode": comparison["mode"], "images": comparison["images"],
               "comparisons": len(comparison["comparisons"]), "optimizer_updates": 0,
               "colab_execution_verified": bool(in_colab),
               "persistence_kind": "google_drive" if in_colab else "local_verified_copy"}
    (workspace / "session.json").write_text(json.dumps(session, indent=2) + "\n", encoding="utf-8")
    destination = persistent_root / run_id
    if destination.exists():
        raise ValueError("Sessione persistente gia presente: usare un nuovo ID.")
    shutil.copytree(workspace, destination)
    receipt = {p.relative_to(destination).as_posix(): sha256(p) for p in destination.rglob("*") if p.is_file()}
    (destination / "persistence.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    verify_session(destination)
    archive_path = persistent_root / (run_id + ".zip")
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in destination.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(destination).as_posix())
    with zipfile.ZipFile(archive_path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archivio persistente non valido.")
    digest = sha256(archive_path)
    archive_path.with_suffix(".zip.sha256").write_text(digest + "  " + archive_path.name + "\n", encoding="utf-8")
    return {"directory": str(destination), "archive": str(archive_path), "archive_sha256": digest,
            "files_verified": len(receipt), "session": session}
