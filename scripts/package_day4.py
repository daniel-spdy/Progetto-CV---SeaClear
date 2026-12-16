"""Consegna a Emilio il percorso sintetico verificato del giorno 4.

Include checkpoint, predizioni e inizializzazione comune. Esclude i pacchetti
artificiali volutamente corrotti dai test e qualsiasi immagine o label reale.
"""

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/consegna-emilio-day4-preparazione.zip"))
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere uno ZIP nuovo dentro outputs/.")
    evidence = ROOT / "Documenti/evidenze/daniel"
    report = json.loads((evidence / "giorno-04-percorso-raw-sintetico.json").read_text(encoding="utf-8"))
    if report["status"] != "PASSED" or report["real_optimizer_updates"] != 0:
        raise ValueError("La consegna richiede una prova sintetica verificata.")
    for name, digest in report["source_sha256"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("Sorgente diversa dalla prova verificata: " + name)
    artifacts = (ROOT / report["artifacts"]).resolve()
    if not artifacts.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Artefatti esterni a outputs/.")
    paths = list((ROOT / "src/seaclear").glob("*.py"))
    paths += [p for p in evidence.glob("giorno-04-*") if p.name != "giorno-04-pacchetto-consegna.json"]
    paths += [ROOT / name for name in (
        "scripts/run_baseline.py", "scripts/check_baseline.py", "scripts/package_day4.py",
        "scripts/check_resume.py", "scripts/receive_pilot.py",
        "configs/check_baseline_day4.json", "configs/baseline_ab_cpu.json", "configs/check_resume_day3.json",
        "requirements-cpu.txt", "requirements-data.txt",
        "Documenti/evidenze/emilio/giorno-02-pacchetto.zip.sha256",
        "Documenti/evidenze/emilio/giorno-02-ricevuta-file.json",
        "Documenti/evidenze/daniel/giorno-03-verifica-tecnica.json",
        "manifests/p12-cpu-v1-sviluppo.csv",
        "outputs/day3-candidate-cpu/initialization.pt", "outputs/day3-candidate-cpu/initialization.json")]
    for folder in ("package", "continuous", "interrupted", "replay"):
        paths += [p for p in (artifacts / folder).rglob("*") if p.is_file()]
    paths += [p for p in artifacts.iterdir() if p.is_file() and p.name != "checksum-probe.json"]
    paths = sorted(set(paths))
    receipt = {p.relative_to(ROOT).as_posix(): sha256(p) for p in paths}
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("receipt.json", json.dumps(receipt, indent=2))
        archive.writestr("LEGGIMI.md",
            "# Giorno 4 di Daniel: preparazione sintetica di A RAW\n\n"
            "Estrarre in una cartella nuova e verificare receipt.json. La struttura "
            "interna conserva i percorsi del repository. Nessun dato reale incluso.\n"
            "La nota Documenti/evidenze/daniel/giorno-04-preparazione-raw.md descrive "
            "comandi, prerequisiti e contenuti. Dopo commit e push usare il codice "
            "aggiornato del repository con la .venv CPU e i requisiti dati.\n"
            "L'inizializzazione comune e inclusa sotto outputs/day3-candidate-cpu/. "
            "Se manca localmente, riportare i due file nei percorsi previsti senza "
            "sovrascrivere file diversi. Preparare il pilota dal suo ZIP originale "
            "con scripts/receive_pilot.py se non e gia estratto.\n"
            "Ripetere poi scripts/check_baseline.py --output outputs/verifica-emilio-day4. "
            "I passi Adam usano soltanto fixture artificiali. Non avviare A reale "
            "prima della consegna e delle verifiche dei dati del giorno 4.\n")
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError("CRC dello ZIP finale non valido.")
        for name, digest in receipt.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError("Contenuto archiviato diverso: " + name)
    digest = sha256(output)
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    summary = {"status": "READY_AWAITING_COMMIT_AND_RECEIPT", "archive": output.relative_to(ROOT).as_posix(),
               "archive_sha256": digest, "archive_bytes": output.stat().st_size,
               "receipt_files_verified": len(receipt), "contains_real_images": False,
               "real_optimizer_updates": 0}
    (evidence / "giorno-04-pacchetto-consegna.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
