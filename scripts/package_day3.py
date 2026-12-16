"""Confeziona le evidenze del giorno 3 e l'inizializzazione comune per Emilio.

Conserva i sorgenti corrispondenti agli hash dei rapporti e i due checkpoint
sintetici confrontati. Esclude immagini reali, test e pesi dopo il solo profilo.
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
    parser.add_argument("--output", type=Path, default=Path("outputs/consegna-emilio-day3-daniel.zip"))
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere uno ZIP nuovo dentro outputs/.")
    resume = json.loads((ROOT / "outputs/day3-resume-synthetic/report.json").read_text(encoding="utf-8"))
    profile = json.loads((ROOT / "outputs/day3-candidate-cpu/report.json").read_text(encoding="utf-8"))
    if resume["status"] != "PASSED" or profile["status"] != "PASSED":
        raise ValueError("Le verifiche devono essere completate prima della consegna.")
    for report in (resume, profile):
        for name, digest in report["source_sha256"].items():
            if sha256(ROOT / name) != digest:
                # La decisione del giorno 3 cambia soltanto lo stato amministrativo
                # della config. Conserviamo anche i byte originali della prova.
                if name != "configs/baseline_ab_cpu.json":
                    raise ValueError("Sorgente diversa da quella verificata: " + name)
                snapshot = ROOT / "outputs/day3-candidate-cpu/executed-config.json"
                if sha256(snapshot) != digest:
                    raise ValueError("Snapshot della configurazione misurata non valido.")
                measured = json.loads(snapshot.read_text(encoding="utf-8"))
                delivered = json.loads((ROOT / name).read_text(encoding="utf-8"))
                administrative = {"description", "status", "day3_review", "preflight_required"}
                if ({k: v for k, v in measured.items() if k not in administrative}
                        != {k: v for k, v in delivered.items() if k not in administrative}):
                    raise ValueError("I parametri tecnici differiscono da quelli misurati.")
                expected_checks = ["day3_technical_review_passed" if v == "joint_compute_profile_confirmed" else v
                                   for v in measured["preflight_required"]]
                if delivered["preflight_required"] != expected_checks:
                    raise ValueError("Controlli preliminari modificati oltre la chiusura tecnica.")
    if sha256(ROOT / profile["initialization"]["checkpoint"]) != profile["initialization"]["checkpoint_sha256"]:
        raise ValueError("Inizializzazione modificata dopo la verifica.")
    paths = list((ROOT / "src/seaclear").glob("*.py"))
    paths += [p for p in (ROOT / "Documenti/evidenze/daniel").glob("giorno-03-*.json")
              if p.name != "giorno-03-pacchetto-consegna.json"]
    paths += [ROOT / name for name in (
        "Documenti/evidenze/daniel/giorno-03-metodo-e-consegna.md",
        "Documenti/evidenze/daniel/giorno-03-verifica-tecnica.md",
        "configs/check_resume_day3.json", "configs/baseline_ab_cpu.json",
        "scripts/check_resume.py", "scripts/profile_candidate.py", "scripts/package_day3.py",
        "scripts/run_pilot.py", "scripts/check_pilot.py",
        "requirements-cpu.txt", "requirements-data.txt",
        "manifests/p12-cpu-v1-sviluppo.csv",
        "outputs/day3-candidate-cpu/initialization.pt",
        "outputs/day3-candidate-cpu/initialization.json",
        "outputs/day3-candidate-cpu/executed-config.json",
        "outputs/day3-candidate-cpu/report.json")]
    paths += [p for p in (ROOT / "outputs/day3-resume-synthetic").rglob("*")
              if p.is_file() and p.name != "intermediate-rejected.pt"]
    paths = sorted(set(paths))
    receipt = {p.relative_to(ROOT).as_posix(): sha256(p) for p in paths}
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("receipt.json", json.dumps(receipt, indent=2))
        archive.writestr("LEGGIMI.md",
            "# Consegna del giorno 3 di Daniel\n\n"
            "Estrarre in una cartella nuova. Lo ZIP riproduce i percorsi del repository; "
            "non estrarlo sopra una copia di lavoro esistente.\n"
            "L'inizializzazione comune e in outputs/day3-candidate-cpu/initialization.pt, "
            "con ricevuta JSON adiacente. I due checkpoint della prova di ripresa sono "
            "in outputs/day3-resume-synthetic/continuous/ e interrupted/.\n"
            "Verificare receipt.json prima di usare i file. Il codice e incluso e si "
            "condivide anche tramite il commit Git dell'incremento.\n"
            "La nota Documenti/evidenze/daniel/giorno-03-metodo-e-consegna.md "
            "descrive risultati, limiti, comandi e conferme richieste a Emilio.\n"
            "Nessuna corsa RAW/Enhanced avviata. Configurazione tecnica fissata da Daniel "
            "e controllo incrociato completato; servono pacchetto di sviluppo e controlli "
            "del giorno 4. Nessuna firma o nuova ricezione di Emilio viene presunta.\n")
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError("CRC dello ZIP finale non valido.")
        for name, digest in receipt.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError("File archiviato non verificato: " + name)
    digest = sha256(output)
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    summary = {"status": "READY_AWAITING_COMMIT_AND_RECEIPT", "archive": output.relative_to(ROOT).as_posix(),
               "archive_sha256": digest, "archive_bytes": output.stat().st_size,
               "receipt_files_verified": len(receipt), "initialization_sha256": profile["initialization"]["checkpoint_sha256"]}
    evidence = ROOT / "Documenti/evidenze/daniel/giorno-03-pacchetto-consegna.json"
    evidence.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
