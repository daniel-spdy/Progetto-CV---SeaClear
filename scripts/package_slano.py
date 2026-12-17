"""Consegna il replay completo e le metriche senza duplicare gli ingressi.

L'avvio Colab contiene codice, RGB, riferimenti e migliori. Questa consegna
aggiunge tutti i risultati e i file mancanti della sessione verificata: i due
archivi insieme ricostruiscono la sessione completa con ricevuta originale.
"""

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verification", type=Path, required=True)
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--startup", type=Path, default=Path("outputs/colab/avvio-slano50-ABC.zip"))
    parser.add_argument("--output", type=Path, default=Path("outputs/consegna-emilio-day11-slano.zip"))
    args = parser.parse_args()
    verification = json.loads((ROOT / args.verification).read_text(encoding="utf-8"))
    evaluation = ROOT / args.evaluation
    metrics = json.loads((evaluation / "report.json").read_text(encoding="utf-8"))
    if verification["status"] != "PASSED" or not verification["fresh_kernel_restore_verified"] or metrics["status"] != "PASSED":
        raise ValueError("Servono notebook, ripresa e metriche verificati.")
    startup, output = ROOT / args.startup, (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere uno ZIP nuovo dentro outputs/.")
    if sha256(startup.read_bytes()) != startup.with_suffix(".zip.sha256").read_text().split()[0]:
        raise ValueError("Avvio diverso dal suo SHA.")
    with zipfile.ZipFile(startup) as z:
        base = json.loads(z.read("receipt.json"))
        if z.testzip() is not None or any(sha256(z.read(n)) != h for n, h in base.items()):
            raise ValueError("Ricevuta dell'avvio non valida.")
    session = Path(verification["sessions"][0])
    persistence = json.loads((session / "persistence.json").read_text())
    if any(sha256((session / n).read_bytes()) != h for n, h in persistence.items()):
        raise ValueError("Sessione modificata dopo il collaudo.")
    files = {}
    for path in session.rglob("*"):
        if path.is_file():
            name, data = path.relative_to(session).as_posix(), path.read_bytes()
            if name in base and sha256(data) == base[name]:
                continue
            files["sessione/" + name] = data
    for path in evaluation.rglob("*"):
        if path.is_file():
            files["metriche/" + path.relative_to(evaluation).as_posix()] = path.read_bytes()
    verification_root = ROOT / args.verification.parent
    for name in ("notebook-eseguito-1.ipynb", "notebook-eseguito-2.ipynb", "report.json"):
        files["collaudo/" + name] = (verification_root / name).read_bytes()
    for path in (ROOT / "Documenti/evidenze/daniel").glob("giorno-11-*"):
        # Le ricevute finali sono esterne al pacchetto per evitare autoriferimenti.
        if path.name in {"giorno-11-slano-consegna.json", "giorno-11-trasporto-verifica.json"}:
            continue
        files["evidenze/" + path.name] = path.read_bytes()
    assembly = {"base_archive": args.startup.as_posix(), "base_archive_sha256": sha256(startup.read_bytes()),
                "overlay": "sessione/", "receipt": "persistence.json", "images": 50,
                "description": "Estrarre l'avvio e sovrapporre sessione/ per ricostruire tutti i file originali. Verificare poi persistence.json.",
                "optimizer_updates": 0, "lokrum_images_used": 0}
    files["ricostruzione.json"] = (json.dumps(assembly, indent=2) + "\n").encode()
    receipt = {n: sha256(b) for n, b in files.items()}
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items():
            z.writestr(n, data)
        z.writestr("receipt.json", json.dumps(receipt, indent=2) + "\n")
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None or any(sha256(z.read(n)) != h for n, h in receipt.items()):
            raise ValueError("Consegna non valida.")
    digest = sha256(output.read_bytes())
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    # La prova scientifica locale e la portabilita Colab restano evidenze distinte.
    colab_evidence = files.get("evidenze/giorno-11-colab-verifica.json")
    colab_verified = bool(colab_evidence and json.loads(colab_evidence)["status"] == "PASSED")
    result = {"status": "PASSED", "archive": output.relative_to(ROOT).as_posix(),
              "archive_bytes": output.stat().st_size, "archive_sha256": digest,
              "receipt_files_verified": len(receipt), "base_archive": assembly,
              "scientific_device": "cpu", "colab_execution_verified": colab_verified,
              "scope": "local_CPU_results_with_separate_Colab_evidence"}
    (ROOT / "Documenti/evidenze/daniel/giorno-11-slano-consegna.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "base_archive"}, indent=2))


if __name__ == "__main__":
    main()
