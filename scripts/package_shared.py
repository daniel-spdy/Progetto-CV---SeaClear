"""Consegna C con tre indici standard, stesso checkpoint e prove di verifica."""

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
    parser.add_argument("--run", type=Path, default=Path("outputs/C-shared-p12-cpu-v1-seed42"))
    parser.add_argument("--output", type=Path, default=Path("outputs/consegna-emilio-C-shared-finale.zip"))
    args = parser.parse_args()
    run, output = ROOT / args.run, ROOT / args.output
    if output.exists() or not output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere uno ZIP nuovo dentro outputs/.")
    evidence = ROOT / "Documenti/evidenze/daniel/giorno-09-C-finale.json"
    result = json.loads(evidence.read_text(encoding="utf-8"))
    if result["status"] != "PASSED" or result["verification"]["updates"] != 2000:
        raise ValueError("C non e completa e verificata.")
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    assert result["run_report"] == report
    paths = {p.relative_to(run).as_posix(): p for p in run.rglob("*") if p.is_file()
             and not p.relative_to(run).parts[0].startswith("predictions-")}
    predictions = ROOT / report["predictions_directory"]
    for p in predictions.rglob("*"):
        if p.is_file():
            paths[p.relative_to(predictions).as_posix()] = p
    evaluation = run.with_name(run.name + "-valutazione-finale")
    for p in evaluation.rglob("*"):
        if p.is_file():
            paths["evaluation/" + p.relative_to(evaluation).as_posix()] = p
    paths["replay_report.json"] = run.with_name(run.name + "-inferenza-finale") / "report.json"
    for name in ("giorno-08-decisione-C.md", "giorno-08-C-verifica-sintetica.json", "giorno-08-C-prima-epoca.json",
                 "giorno-09-C-finale.json", "giorno-09-C-finale.md", "giorno-09-C-verifica-portabilita.json"):
        paths["provenance/" + name] = evidence.parent / name
    for name in ("initialization.pt", "initialization.json"):
        paths["initialization/" + name] = ROOT / "outputs/day3-candidate-cpu" / name
    for name in ("check_shared_training.py", "check_shared_final.py", "package_shared.py", "evaluate_shared_views.py",
                 "evaluate_pilot.py", "evaluate_day6_domains.py", "review_day5_raw.py", "prepare_pilot.py", "check_baseline.py"):
        paths["code/scripts/" + name] = ROOT / "scripts" / name
    paths["ATTRIBUZIONE.txt"] = ROOT / "outputs/sviluppo-ricevuto/ATTRIBUZIONE.txt"
    receipt = {n: sha256(p) for n, p in paths.items()}
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in sorted(paths.items()):
            z.write(path, name)
        z.writestr("receipt.json", json.dumps(receipt, indent=2) + "\n")
    if output.stat().st_size >= 100 * 1024 * 1024:
        raise ValueError("Archivio oltre 100 MiB: concordare trasporto degli artefatti prima del commit.")
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist())) == len(receipt) + 1
        assert all(hashlib.sha256(z.read(n)).hexdigest() == h for n, h in receipt.items())
    digest = sha256(output)
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    summary = {"status": "READY_AWAITING_COMMIT_AND_RECEIPT", "archive": output.relative_to(ROOT).as_posix(),
               "archive_sha256": digest, "archive_bytes": output.stat().st_size,
               "receipt_files_verified": len(receipt), "completed_epochs": 20, "optimizer_updates": 2000,
               "selected_epoch": report["training"]["best_epoch"], "thresholds": report["selected_thresholds"]}
    (evidence.parent / "giorno-09-C-consegna.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
