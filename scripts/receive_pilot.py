"""Verifica ed estrae lo ZIP originale di Emilio per il lavoro di Daniel.

Confronta SHA-256, CRC e ricevuta dei file prima dell'estrazione. Non ricostruisce
il pacchetto e non sovrascrive una cartella esistente.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("outputs/giorno-02-pilota/pacchetto-pilota.zip"))
    parser.add_argument("--destination", type=Path, default=Path("outputs/pilota-ricevuto"))
    parser.add_argument("--report", type=Path, default=Path("outputs/verifiche/pilota-ricezione.json"))
    args = parser.parse_args()
    archive_path = (ROOT / args.archive).resolve()
    destination = (ROOT / args.destination).resolve()
    if destination.exists() or not destination.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    evidence = ROOT / "Documenti/evidenze/emilio"
    expected_hash = (evidence / "giorno-02-pacchetto.zip.sha256").read_text(encoding="utf-8").split()[0]
    expected_receipt = json.loads((evidence / "giorno-02-ricevuta-file.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    if digest != expected_hash:
        raise ValueError("Lo SHA-256 dello ZIP non coincide con la consegna di Emilio.")

    with zipfile.ZipFile(archive_path) as archive:
        # L'insieme dei file deve coincidere con il pacchetto documentato, senza duplicati.
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != set(expected_receipt) | {"receipt.json"}:
            raise ValueError("Contenuto dello ZIP diverso dalla ricevuta condivisa.")
        if archive.testzip() is not None:
            raise ValueError("Controllo CRC dello ZIP fallito.")
        if json.loads(archive.read("receipt.json")) != expected_receipt:
            raise ValueError("Ricevuta interna diversa da quella condivisa tramite Git.")
        for name in names:
            if not (destination / name).resolve().is_relative_to(destination):
                raise ValueError("Percorso esterno alla cartella di estrazione.")
        for name, expected in expected_receipt.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != expected:
                raise ValueError("Hash non corrispondente per " + name)
        archive.extractall(destination)

    report = {"status": "PASSED", "responsible": "Daniel Spedicato",
              "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "source": "ZIP originale condiviso da Emilio e tracciato da Git",
              "archive": archive_path.relative_to(ROOT).as_posix(),
              "archive_bytes": archive_path.stat().st_size, "archive_sha256": digest,
              "destination": destination.relative_to(ROOT).as_posix(),
              "receipt_files_verified": len(expected_receipt), "crc_ok": True,
              "manifest_sha256": hashlib.sha256((destination / "manifest.csv").read_bytes()).hexdigest()}
    output = ROOT / args.report
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
