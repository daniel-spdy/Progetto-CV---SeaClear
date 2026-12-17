"""Verifica il blocco approvato di dati, codice, checkpoint e soglie.

Controlla soltanto l'impronta del manifest riservato: non legge immagini o
annotazioni di Lokrum e non autorizza il test. Il commit finale e il replay
completo di Slano sono passaggi distinti da registrare prima della campagna.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/final_protocol.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una destinazione nuova dentro outputs/.")
    config_path = ROOT / args.config
    config = json.loads(config_path.read_text(encoding="utf-8"))
    proposal_spec = config["source_proposal"]
    proposal_bytes = (ROOT / proposal_spec["path"]).read_bytes()
    if sha256(proposal_bytes.replace(b"\r\n", b"\n")) != proposal_spec["sha256_LF"]:
        raise ValueError("Proposta approvata modificata.")
    proposal = json.loads(proposal_bytes)
    for key in ("selection_id", "data", "primary_comparison", "secondary_comparison", "checkpoints",
                "operative_methods", "proposed_official_inference_device", "scoring",
                "optional_extension_proposal", "excluded_extensions"):
        if config[key] != proposal[key]:
            raise ValueError("Scelta diversa dalla proposta approvata: " + key)
    checked = {}
    for name, expected in config["source_sha256_LF"].items():
        actual = sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n"))
        if actual != expected:
            raise ValueError("Sorgente o configurazione cambiati: " + name)
        checked[name] = actual
    for name, expected in config["data"]["canonical_manifest_sha256"].items():
        # Si verifica il manifest riservato come sequenza di byte, senza aprire il test.
        if sha256((ROOT / "manifests" / name).read_bytes()) != expected:
            raise ValueError("Manifest diverso da quello approvato: " + name)
    development = ROOT / "outputs/giorno-04-sviluppo/pacchetto-sviluppo-p12-cpu-v1.zip"
    if sha256(development.read_bytes()) != config["data"]["development_archive_sha256"]:
        raise ValueError("Archivio di sviluppo cambiato.")
    checkpoints = {}
    for method, spec in config["checkpoints"].items():
        archive = ROOT / spec["archive"]
        if sha256(archive.read_bytes()) != spec["archive_sha256"]:
            raise ValueError("Consegna dei pesi cambiata: " + method)
        with zipfile.ZipFile(archive) as z:
            receipt = json.loads(z.read("receipt.json"))
            if z.testzip() is not None or len(z.namelist()) != len(set(z.namelist())):
                raise ValueError("Archivio corrotto: " + method)
            if set(z.namelist()) != set(receipt) | {"receipt.json"}:
                raise ValueError("Ricevuta incompleta: " + method)
            if any(sha256(z.read(name)) != digest for name, digest in receipt.items()):
                raise ValueError("Artefatto cambiato: " + method)
            if sha256(z.read("checkpoint_best.pt")) != spec["checkpoint_best_sha256"]:
                raise ValueError("Checkpoint diverso: " + method)
            report = json.loads(z.read("report.json"))
            thresholds = report.get("selected_thresholds", {method: report["training"]["selected_threshold"]})
            if thresholds != spec["thresholds"] or report["training"]["best_epoch"] != spec["epoch"]:
                raise ValueError("Epoca o soglie diverse: " + method)
            checkpoints[method] = {"receipt_files_verified": len(receipt), "thresholds": thresholds,
                                   "checkpoint_sha256": spec["checkpoint_best_sha256"]}
    result = {"status": "PASSED", "scope": "approved_development_lock_only",
              "git_head_at_verification": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "config_sha256_LF": sha256(config_path.read_bytes().replace(b"\r\n", b"\n")),
              "sources_verified": checked, "checkpoints": checkpoints,
              "final_delivery_commit_recorded": config["approved_delivery_commit"] is not None,
              "clean_full_slano_replay_verified_by_this_check": False,
              "optimizer_updates": 0, "network_training_budget_consumed": 0,
              "lokrum_images_opened": 0, "test_access_authorized": False}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "sources": len(checked), "checkpoints": len(checkpoints),
                      "test_access_authorized": False}, indent=2))


if __name__ == "__main__":
    main()
