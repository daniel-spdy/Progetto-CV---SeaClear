"""Confeziona predizioni ufficiali e avvio della riproduzione Lokrum.

La consegna dei risultati mantiene report.json e le cinque cartelle alla
radice, come richiesto dal valutatore di Emilio. Gli archivi sono condivisi
in parti con SHA senza cambiare i byte originali o le predizioni.
"""

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from colab_archive_parts import split_archive

ROOT = Path(__file__).resolve().parents[1]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def archive_files(output, files):
    if output.exists():
        raise ValueError("Non sovrascrivere una consegna esistente.")
    receipt = {n: sha256(p if isinstance(p, bytes) else p.read_bytes()) for n, p in files.items()}
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in sorted(files.items()):
            if isinstance(path, bytes):
                z.writestr(name, path)
            else:
                z.write(path, name)
        z.writestr("receipt.json", json.dumps(receipt, indent=2) + "\n")
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None or len(z.namelist()) != len(set(z.namelist())) or any(sha256(z.read(n)) != h for n, h in receipt.items()):
            raise ValueError("Archivio non valido.")
    digest = sha256(output.read_bytes())
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    manifest = split_archive(output)
    return {"archive": output.relative_to(ROOT).as_posix(), "archive_bytes": output.stat().st_size,
            "archive_sha256": digest, "receipt_files_verified": len(receipt),
            "parts_manifest": manifest.relative_to(ROOT).as_posix()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notebook-verification", type=Path, required=True)
    parser.add_argument("--delivery-only", action="store_true", help="Aggiorna solo la consegna, preservando l'avvio gia usato in Colab.")
    args = parser.parse_args()
    official = ROOT / "outputs/p12-cpu-v1-final-v1-lokrum-inferenza"
    validation = json.loads((ROOT / "Documenti/evidenze/daniel/giorno-11-lokrum-predizioni-verifica.json").read_text())
    notebook = json.loads((ROOT / args.notebook_verification).read_text())
    if validation["status"] != "PASSED" or validation["images"] != 100 or notebook["status"] != "PASSED" or notebook["identical_npy"] != 500:
        raise ValueError("Servono risultati ufficiali e riproduzione verificati.")
    workspace = Path(notebook["workspace"])
    # L'avvio contiene i riferimenti ufficiali; non contiene annotazioni o maschere target.
    startup_files = {p.relative_to(workspace).as_posix(): p for name in ("code", "bundle", "inputs", "references")
                     for p in (workspace / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    if (workspace / "code/notebooks/seaclear_lokrum.ipynb").read_bytes() != (ROOT / "notebooks/seaclear_lokrum.ipynb").read_bytes():
        raise ValueError("Notebook cambiato dopo la verifica.")
    if args.delivery_only:
        # L'archivio usato nella prova reale mantiene impronta e ricevuta originali.
        previous = json.loads((ROOT / "Documenti/evidenze/daniel/giorno-11-lokrum-consegna.json").read_text())
        startup = previous["colab_startup"]
        if sha256((ROOT / startup["archive"]).read_bytes()) != startup["archive_sha256"]:
            raise ValueError("Avvio originale diverso dalla ricevuta.")
    else:
        startup = archive_files(ROOT / "outputs/colab/avvio-lokrum-ABC.zip", startup_files)
    predictions = official / "predictions"
    delivered = {p.relative_to(predictions).as_posix(): p for p in predictions.rglob("*") if p.is_file()}
    for name in ("final_protocol.json", "freeze_registration.json", "daniel_access.json", "emilio_access.json", "pipeline_validation.json", "campaign_inputs.json"):
        delivered["provenienza/" + name] = official / "bundle" / name
    for path in (official / "code").rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            delivered["code/" + path.relative_to(official / "code").as_posix()] = path
    for path in (ROOT / "Documenti/evidenze/daniel").glob("giorno-*-lokrum*"):
        if not path.is_file() or path.name == "giorno-11-lokrum-consegna.json":
            continue
        delivered["evidenze/" + path.name] = path
    pipeline_note = ROOT / "Documenti/evidenze/daniel/giorno-11-pipeline-finale-collaudo.json"
    delivered["evidenze/" + pipeline_note.name] = pipeline_note
    note = ROOT / "Documenti/evidenze/daniel/giorno-11-inferenza-lokrum.md"
    delivered["evidenze/" + note.name] = note
    instructions = (
        "# Consegna ufficiale Lokrum\n\n"
        "report.json e le cinque cartelle alla radice sono il riferimento CPU locale per Emilio.\n"
        "Verificare receipt.json prima della valutazione.\n\n"
        "[Guida completa, provenienza e comandi](evidenze/giorno-11-inferenza-lokrum.md).\n"
    )
    if "evidenze/giorno-11-lokrum-colab-esito.md" in delivered:
        instructions += "[Esito della riproduzione Colab](evidenze/giorno-11-lokrum-colab-esito.md).\nLe evidenze Colab restano separate dalle predizioni ufficiali.\n"
    delivered["ISTRUZIONI.md"] = instructions.encode("utf-8")
    delivery = archive_files(ROOT / "outputs/consegna-emilio-lokrum.zip", delivered)
    colab_evidence = ROOT / "Documenti/evidenze/daniel/giorno-11-lokrum-colab-verifica.json"
    colab_verified = colab_evidence.is_file() and json.loads(colab_evidence.read_text())["status"] == "PASSED"
    result = {"status": "PASSED", "campaign_id": "p12-cpu-v1-final-v1-lokrum", "scientific_device": "cpu",
              "images": 100, "outputs": 5, "official_delivery": delivery, "colab_startup": startup,
              "colab_execution_verified": colab_verified, "test_metrics_computed": False,
              "optimizer_updates": 0, "network_training_budget_consumed": 0}
    (ROOT / "Documenti/evidenze/daniel/giorno-11-lokrum-consegna.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
