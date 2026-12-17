"""Confeziona l'avvio Colab/locale da una preparazione gia verificata.

Il pacchetto contiene i soli migliori, RGB, riferimenti predetti e codice.
Esclude cache, stato di training e risultati delle sessioni precedenti.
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
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("outputs/colab/avvio-inferenza-ABC.zip"))
    parser.add_argument("--verification", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, default=Path("Documenti/evidenze/daniel/giorno-10-inferenza-consegna.json"))
    args = parser.parse_args()
    workspace, output = ROOT / args.workspace, ROOT / args.output
    verification = json.loads((ROOT / args.verification).read_text())
    if verification["status"] != "PASSED" or not verification["fresh_kernel_restore_verified"]:
        raise ValueError("Il notebook non risulta verificato in due kernel reali.")
    if output.exists() or not output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere uno ZIP nuovo dentro outputs/.")
    paths = {p.relative_to(workspace).as_posix(): p for name in ("code", "bundle", "inputs", "references")
             for p in (workspace / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    # Anche notebook, requisiti e configurazione devono coincidere con la prova.
    for name, path in paths.items():
        if name.startswith("code/"):
            source = ROOT / Path(name).relative_to("code")
            if path.read_bytes() != source.read_bytes():
                raise ValueError("File cambiato dopo la verifica: " + name)
    receipt = {n: sha256(p.read_bytes()) for n, p in paths.items()}
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in sorted(paths.items()):
            z.write(path, name)
        z.writestr("receipt.json", json.dumps(receipt, indent=2) + "\n")
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist())) == len(receipt) + 1
        assert all(sha256(z.read(n)) == h for n, h in receipt.items())
    digest = sha256(output.read_bytes())
    output.with_suffix(".zip.sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    result = {"status": "READY_FOR_COLAB_EXECUTION", "archive": output.relative_to(ROOT).as_posix(),
              "archive_sha256": digest, "archive_bytes": output.stat().st_size, "receipt_files_verified": len(receipt),
              "local_kernels_verified": 2, "colab_execution_verified": False, "cuda_execution_verified": False,
              "network_training_budget_consumed": 0}
    result["images"] = verification.get("images", 4)
    (ROOT / args.evidence).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
