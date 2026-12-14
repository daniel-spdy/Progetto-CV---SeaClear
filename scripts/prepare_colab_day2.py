"""Prepara il codice corrente per Colab senza richiedere un commit intermedio.

Il pacchetto contiene i due ZIP originali, sorgenti e impronte verificabili.
Non include ambiente Windows, dataset completo o immagini di Lokrum.
"""

import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    destination = ROOT / "outputs/colab/avvio-giorno02.zip"
    if destination.exists():
        raise ValueError("Il pacchetto esiste gia: conservarlo prima di prepararne uno nuovo.")
    paths = list((ROOT / "src/seaclear").glob("*.py"))
    paths += [ROOT / p for p in (
        "scripts/profile_pilot.py", "scripts/receive_pilot.py", "scripts/check_pilot.py",
        "scripts/evaluate_pilot.py", "requirements-colab.txt",
        "notebooks/seaclear_pilota_colab.ipynb",
        "Documenti/evidenze/emilio/giorno-02-pacchetto.zip.sha256",
        "Documenti/evidenze/emilio/giorno-02-ricevuta-file.json",
        "outputs/giorno-02-pilota/pacchetto-pilota.zip",
        "outputs/consegna-emilio-day2-pilot-002.zip")]
    expected = {
        "outputs/giorno-02-pilota/pacchetto-pilota.zip": "bbdbe1643299ec07412d19be1480fbf034ea6c821d8d089b2902d22291336ca8",
        "outputs/consegna-emilio-day2-pilot-002.zip": "96372a334cb9645cdfa2cab0bdee399e48089c47806d285c8ad862adbbd88efb",
    }
    receipt = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if any(receipt[name] != digest for name, digest in expected.items()):
        raise ValueError("Uno degli archivi non coincide con la consegna verificata.")
    provenance = {
        "description": "Snapshot per misurare il pilota reale in Colab prima del commit definitivo.",
        "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "working_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()),
        "files_sha256": receipt,
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("snapshot.json", json.dumps(provenance, indent=2, ensure_ascii=False))
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None:
            raise ValueError("CRC del pacchetto non valido.")
        for name, digest in receipt.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError("Copia non verificata: " + name)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix(".zip.sha256").write_text(digest + "  " + destination.name + "\n", encoding="utf-8")
    print(destination)
    print("SHA-256:", digest)


if __name__ == "__main__":
    main()
