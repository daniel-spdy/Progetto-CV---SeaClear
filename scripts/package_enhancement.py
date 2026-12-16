"""Confeziona la ricetta Enhanced verificata e le tavole per Emilio.

Il pacchetto conserva anche il rapporto automatico precedente alla revisione
visiva. La decisione conclusiva resta nell'evidenza personale di Daniel.
"""

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=Path("outputs/giorno-06-enhancement"))
    parser.add_argument("--output", type=Path, default=Path("outputs/consegna-emilio-day6-enhancement.zip"))
    args = parser.parse_args()
    audit = (ROOT / args.audit).resolve()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere uno ZIP nuovo dentro outputs/.")
    evidence_path = ROOT / "Documenti/evidenze/daniel/giorno-06-enhancement.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    report = json.loads((audit / "report.json").read_text(encoding="utf-8"))
    if (evidence["status"] != "PASSED" or not evidence["visual_review"]["completed"]
            or not evidence["recipe_frozen_before_B"] or report["images_verified"] != 250
            or report["optimizer_updates"] != 0):
        raise ValueError("Mancano verifiche automatiche, revisione visiva o congelamento.")
    if sha256(audit / "report.json") != evidence["audit_report_sha256"]:
        raise ValueError("Rapporto automatico diverso da quello revisionato.")
    for name, digest in report["source_sha256"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("Sorgente cambiato dopo la verifica: " + name)
    paths = {"audit/" + p.relative_to(audit).as_posix(): p for p in audit.rglob("*") if p.is_file()}
    for name in ("giorno-06-enhancement.json", "giorno-06-enhancement.md"):
        paths["provenance/" + name] = evidence_path.parent / name
    paths["code/scripts/package_enhancement.py"] = Path(__file__).resolve()
    paths["configs/enhancement_wb_clahe.json"] = ROOT / "configs/enhancement_wb_clahe.json"
    receipt = {name: sha256(p) for name, p in sorted(paths.items())}
    attribution = ((ROOT / "outputs/sviluppo-ricevuto/ATTRIBUZIONE.txt").read_text(encoding="utf-8")
                   + "\nQuesta consegna conserva tavole derivate con ridimensionamento, White Balance e CLAHE; "
                   "non duplica il pacchetto dati originale.\n").encode("utf-8")
    receipt["ATTRIBUZIONE.txt"] = hashlib.sha256(attribution).hexdigest()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in sorted(paths.items()):
            archive.write(path, name)
        archive.writestr("ATTRIBUZIONE.txt", attribution)
        archive.writestr("receipt.json", json.dumps(receipt, indent=2) + "\n")
    with zipfile.ZipFile(output) as archive:
        if (archive.testzip() is not None or len(archive.namelist()) != len(receipt) + 1
                or set(archive.namelist()) != set(receipt) | {"receipt.json"}):
            raise ValueError("ZIP con CRC, elenco o nomi duplicati non validi.")
        if any(hashlib.sha256(archive.read(name)).hexdigest() != digest for name, digest in receipt.items()):
            raise ValueError("Un file dello ZIP non coincide con la ricevuta.")
    digest = sha256(output)
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    summary = {"status": "READY_AWAITING_COMMIT_AND_RECEIPT", "archive": output.relative_to(ROOT).as_posix(),
               "archive_sha256": digest, "archive_bytes": output.stat().st_size,
               "receipt_files_verified": len(receipt), "recipe_sha256": report["recipe_sha256"],
               "optimizer_updates": 0, "network_training_budget_consumed": 0}
    (evidence_path.parent / "giorno-06-enhancement-consegna.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
