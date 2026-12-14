"""Prepara per Emilio lo ZIP di checkpoint, predizioni e verifiche del pilota.

L'archivio contiene index.csv alla radice e probabilità con percorsi relativi.
Le immagini e le maschere di riferimento restano nel pacchetto originale ricevuto.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("outputs/daniel-day2-pilot-002"))
    parser.add_argument("--evaluation", type=Path, default=Path("outputs/daniel-day2-pilot-002-metriche"))
    parser.add_argument("--replay", type=Path, default=Path("outputs/daniel-day2-pilot-002-riproduzione"))
    parser.add_argument("--output", type=Path, default=Path("outputs/consegna-emilio-day2-pilot-002"))
    args = parser.parse_args()
    run, evaluation, replay, output = (ROOT / p for p in (args.run, args.evaluation, args.replay, args.output))
    output = output.resolve()
    archive_path = output.with_suffix(".zip")
    if not output.is_relative_to((ROOT / "outputs").resolve()) or output.exists() or archive_path.exists():
        raise ValueError("Scegliere una destinazione nuova dentro outputs/.")
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    metrics = json.loads((evaluation / "metriche.json").read_text(encoding="utf-8"))
    if report["status"] != "PASSED" or metrics["manifest_sha256"] != report["manifest_sha256"]:
        raise ValueError("Corsa o manifest della valutazione non validi.")
    checkpoint = run / "checkpoint_last.pt"
    if sha256(checkpoint) != report["checkpoint_sha256"]:
        raise ValueError("Checkpoint modificato dopo l'inferenza.")
    rows = list(csv.DictReader((run / "index.csv").open(encoding="utf-8", newline="")))
    if len(rows) != 8 or {row["sample_id"] for row in rows} != {row["sample_id"] for row in metrics["per_image"]}:
        raise ValueError("Sono richiesti tutti e soli gli otto ID di Slano.")
    for row in rows:
        # La riproduzione è una nuova inferenza dagli stessi pesi, non un secondo training.
        if sha256(run / row["probability_path"]) != sha256(replay / row["probability_path"]):
            raise ValueError("Probabilità non riproducibili per " + row["sample_id"])

    shutil.copytree(run, output)
    shutil.copytree(evaluation, output / "evaluation")
    shutil.copy2(replay / "report.json", output / "replay_report.json")
    provenance = output / "provenance"
    provenance.mkdir()
    for source in ("pilota-ricezione.json", "pilota-ricevuto.json",
                   "giorno-02-ambiente-daniel.json", "giorno-02-installazione-dati-daniel.json",
                   "giorno-02-predizioni-daniel.json"):
        shutil.copy2(ROOT / "outputs/verifiche" / source, provenance / source)
    # Anche gli strumenti operativi aggiunti dopo il training accompagnano la consegna.
    for name in ("package_pilot.py", "receive_pilot.py", "check_environment.py"):
        shutil.copy2(ROOT / "scripts" / name, output / "code/scripts" / name)
    attribution = (ROOT / report["config"]["data_root"] / "ATTRIBUZIONE.txt").read_text(encoding="utf-8")
    (output / "ATTRIBUZIONE.txt").write_text(attribution +
        "Ulteriori derivati: figure RGB/riferimento/predizione, ridimensionamento e impaginazione.\n",
        encoding="utf-8")
    (output / "LEGGIMI.md").write_text(
        "# Consegna pilota di Daniel a Emilio\n\n"
        "Corsa: " + report["run_id"] + ". Sei aggiornamenti CPU, soglia 0.5.\n"
        "Commit di base: " + report["commit_base"] + ". Il codice eseguito era in working tree; "
        "gli hash e lo snapshot in code/ ne conservano la versione effettiva.\n\n"
        "Estrarre questo ZIP in una cartella nuova. index.csv e probabilities/ devono restare adiacenti.\n"
        "masks/ contiene PNG 0/1 riproiettati nella geometria originale; le probabilità NPY "
        "restano a 256x256 con padding. Il valutatore rimuove il padding prima della soglia.\n\n"
        "Dal repository aggiornato, usare scripts/evaluate_pilot.py con --root sul pacchetto "
        "originale di Emilio e --predictions-index su questo index.csv; impostare --size 256 "
        "--threshold 0.5 e --output su una cartella nuova.\n\n"
        "Per ripetere l'inferenza, usare scripts/run_pilot.py --checkpoint sul checkpoint_last.pt "
        "di questa cartella e --output su una cartella nuova. Non viene eseguito training.\n\n"
        "Esito preliminare: IoU e Dice 0, maschere vuote. Il pilota verifica la pipeline; "
        "pesi iniziali casuali, encoder congelato e sei passi non sono la baseline P12.\n",
        encoding="utf-8")
    receipt = {p.relative_to(output).as_posix(): sha256(p) for p in sorted(output.rglob("*")) if p.is_file()}
    (output / "delivery_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(output.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(output).as_posix())
    # Rileggiamo l'archivio finale prima di dichiarare la consegna pronta.
    with zipfile.ZipFile(archive_path) as archive:
        if archive.testzip() is not None:
            raise ValueError("CRC dello ZIP finale non valido.")
        for name, digest in receipt.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError("File diverso dopo l'archiviazione: " + name)
    digest = sha256(archive_path)
    archive_path.with_suffix(".zip.sha256").write_text(digest + "  " + archive_path.name + "\n", encoding="utf-8")
    summary = {"status": "READY_AWAITING_TRANSFER_TO_EMILIO", "archive": archive_path.relative_to(ROOT).as_posix(),
               "archive_sha256": digest, "archive_bytes": archive_path.stat().st_size,
               "receipt_files_verified": len(receipt), "checkpoint_sha256": report["checkpoint_sha256"]}
    (ROOT / "outputs/verifiche/giorno-02-consegna-emilio.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
