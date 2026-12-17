"""Prepara il replay completo RGB Slano vincolato al commit di congelamento.

La registrazione del commit e separata dal protocollo immutabile. Il pacchetto
non contiene annotazioni e non autorizza il test geografico.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from prepare_inference import prepare, save

ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "Documenti/evidenze/daniel/giorno-11-registrazione-congelamento.json"


def prepare_full(output):
    output = Path(output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    record = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    protocol = ROOT / "configs/final_protocol.json"
    stored = subprocess.check_output(["git", "show", record["delivery_commit"] + ":configs/final_protocol.json"], cwd=ROOT)
    digest = lambda b: hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()
    if digest(stored) != record["protocol_sha256_LF"] or digest(protocol.read_bytes()) != digest(stored):
        raise ValueError("Il protocollo non coincide con il commit registrato.")
    check_path = output.with_name(output.name + "-blocco.json")
    subprocess.run([sys.executable, str(ROOT / "scripts/verify_freeze.py"), "--output", str(check_path)], check=True)
    workspace = prepare(output, sample_count=50, notebook_path="notebooks/seaclear_slano.ipynb")
    # Non si modifica il protocollo approvato: la ricevuta registra il suo commit.
    (workspace / "bundle/final_protocol.json").write_bytes(protocol.read_bytes())
    (workspace / "bundle/freeze_registration.json").write_bytes(REGISTRATION.read_bytes())
    (workspace / "bundle/lock_verification.json").write_bytes(check_path.read_bytes())
    save(workspace / "bundle/receipt.json", {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
         for p in (workspace / "bundle").iterdir() if p.is_file() and p.name != "receipt.json"})
    return workspace


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(prepare_full(ROOT / args.output))
