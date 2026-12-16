"""Consegna la prima epoca ufficiale di A RAW con pesi, predizioni e verifiche.

L'indice resta alla radice e usa gli stessi due campi concordati con Emilio.
Lo ZIP e una fotografia dell'epoca 1: la corsa originale potra poi proseguire
senza riscrivere questa consegna o modificare la configurazione a 20 epoche.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("outputs/A-raw-p12-cpu-v1-seed42"))
    parser.add_argument("--replay", type=Path, default=Path("outputs/A-raw-p12-cpu-v1-seed42-inferenza-ep01"))
    parser.add_argument("--evaluation", type=Path, default=Path("outputs/A-raw-p12-cpu-v1-seed42-valutazione-ep01"))
    parser.add_argument("--output", type=Path, default=Path("outputs/consegna-emilio-A-raw-ep01.zip"))
    args = parser.parse_args()
    run, replay, evaluation, output = (ROOT / p for p in (args.run, args.replay, args.evaluation, args.output))
    if output.exists() or not output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere uno ZIP nuovo dentro outputs/.")
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    repeat = json.loads((replay / "report.json").read_text(encoding="utf-8"))
    metrics = json.loads((evaluation / "metriche.json").read_text(encoding="utf-8"))
    if report["status"] != "PASSED" or report["synthetic"] or report["training"]["completed_epochs"] != 1:
        raise ValueError("Serve la prima epoca reale completata di A.")
    if report["config"]["epochs"] != 20 or not report["training"]["partial"]:
        raise ValueError("La configurazione deve conservare il budget a 20 epoche.")
    if repeat["status"] != "PASSED" or repeat["optimizer_updates_this_invocation"] != 0:
        raise ValueError("La nuova inferenza non risulta verificata.")
    if sha256(run / "checkpoint_best.pt") != report["checkpoint_sha256"] or repeat["checkpoint_sha256"] != report["checkpoint_sha256"]:
        raise ValueError("Checkpoint diversi tra training e nuova inferenza.")
    predictions, repeated = (ROOT / r["predictions_directory"] for r in (report, repeat))
    with (predictions / "index.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 50 or {r["sample_id"] for r in rows} != {r["sample_id"] for r in metrics["per_image"]}:
        raise ValueError("Servono tutte e sole le 50 predizioni Slano.")
    paths = {}
    for row in rows:
        name = row["probability_path"]
        mask = "masks/" + row["sample_id"] + ".png"
        for relative in (name, mask):
            if sha256(predictions / relative) != sha256(repeated / relative):
                raise ValueError("Nuova inferenza diversa per " + relative)
            paths[relative] = predictions / relative
    paths["index.csv"] = predictions / "index.csv"
    for p in run.rglob("*"):
        if p.is_file() and not p.relative_to(run).parts[0].startswith("predictions-"):
            paths[p.relative_to(run).as_posix()] = p
    for p in evaluation.rglob("*"):
        if p.is_file():
            paths["evaluation/" + p.relative_to(evaluation).as_posix()] = p
    paths["replay_report.json"] = replay / "report.json"
    paths["code/scripts/evaluate_pilot.py"] = ROOT / "scripts/evaluate_pilot.py"
    paths["code/scripts/package_raw_epoch.py"] = Path(__file__).resolve()
    for name in ("giorno-04-ricezione-originale.json", "giorno-04-A-prima-epoca.json",
                 "giorno-04-A-prima-epoca.md"):
        paths["provenance/" + name] = ROOT / "Documenti/evidenze/daniel" / name
    for name in ("initialization.pt", "initialization.json"):
        paths["initialization/" + name] = ROOT / "outputs/day3-candidate-cpu" / name
    receipt = {name: sha256(p) for name, p in sorted(paths.items())}
    attribution = (ROOT / "outputs/sviluppo-ricevuto/ATTRIBUZIONE.txt").read_text(encoding="utf-8")
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in sorted(paths.items()):
            archive.write(path, name)
        generated = {
            "ATTRIBUZIONE.txt": attribution + "Ulteriori derivati: pannelli RGB/riferimento/predizione, probabilita e maschere del modello.\n",
            "LEGGIMI.md": "# A RAW: prima epoca di 20\n\n"
            "Tutti i 50 campioni Slano, soglia 0.5, nessuna ricerca di soglia a questa epoca.\n"
            "Verificare receipt.json prima dell'uso. Il percorso della corsa originale nei "
            "rapporti e conservato come provenienza; in questo ZIP index.csv e alla radice.\n"
            "Pesi per inferenza: checkpoint_best.pt. Ripresa: checkpoint_last.pt. "
            "L'ultimo incorpora anche lo stato del migliore, Adam e gli stati casuali.\n"
            "evaluation/ contiene metriche e 50 pannelli. provenance/ contiene "
            "risultati, limiti e istruzioni di verifica per Emilio.\n"
            "L'inizializzazione comune e inclusa sotto initialization/ per chi non "
            "l'avesse gia ripristinata dal giorno 3. Il pacchetto dati originale e "
            "condiviso nel repository; non e duplicato in questa consegna.\n"
            "A non e conclusa: proseguire la stessa corsa da epoca 2 con config invariata.\n",
        }
        if "effective_config.json" not in paths:
            generated["effective_config.json"] = json.dumps(report["config"], indent=2, ensure_ascii=False) + "\n"
        for name, payload in generated.items():
            data = payload.encode("utf-8")
            receipt[name] = hashlib.sha256(data).hexdigest()
            archive.writestr(name, data)
        archive.writestr("receipt.json", json.dumps(receipt, indent=2))
    with zipfile.ZipFile(output) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())) or set(archive.namelist()) != set(receipt) | {"receipt.json"}:
            raise ValueError("Elenco dello ZIP incoerente o con nomi duplicati.")
        if archive.testzip() is not None:
            raise ValueError("CRC dello ZIP finale non valido.")
        for name, digest in receipt.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError("File archiviato non verificato: " + name)
    digest = sha256(output)
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    summary = {"status": "READY_AWAITING_COMMIT_AND_RECEIPT", "archive": output.relative_to(ROOT).as_posix(),
               "archive_sha256": digest, "archive_bytes": output.stat().st_size,
               "receipt_files_verified": len(receipt), "completed_epochs": 1,
               "configured_epochs": 20, "validation_samples": 50}
    (ROOT / "Documenti/evidenze/daniel/giorno-04-A-consegna.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
