"""Verifica il notebook di riproduzione senza modificare il riferimento ufficiale.

La campagna e la stessa. Il kernel nuovo usa solo RGB e migliori congelati;
i riferimenti sono le predizioni della prima esecuzione CPU. Il ripristino
della sessione salvata viene verificato separatamente senza un altro test.
"""

import argparse
import json
import os
from pathlib import Path
import sys

import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
from prepare_campaign import prepare
from inference_session import verify_session, restore_session

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    output.mkdir(parents=True)
    validation = ROOT / "Documenti/evidenze/daniel/giorno-11-pipeline-finale-collaudo.json"
    reference = ROOT / "outputs/p12-cpu-v1-final-v1-lokrum-inferenza/predictions"
    workspace = prepare(output / "workspace", "test", validation, reference)
    kernels = output / "kernels/seaclear-lokrum"
    kernels.mkdir(parents=True)
    (kernels / "kernel.json").write_text(json.dumps({"argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
        "display_name": "SeaClear Lokrum riproduzione", "language": "python"}), encoding="utf-8")
    notebook = nbformat.read(ROOT / "notebooks/seaclear_lokrum.ipynb", as_version=4)
    nbformat.validate(notebook)
    manager = KernelManager(kernel_name="seaclear-lokrum", kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels.parent)]))
    client = NotebookClient(notebook, km=manager, timeout=900, allow_errors=False)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", SEACLEAR_DEVICE="cpu",
               SEACLEAR_INFERENCE_WORKSPACE=str(workspace), SEACLEAR_PERSISTENT_ROOT=str(output / "persistent"))
    env.pop("SEACLEAR_PREVIOUS_SESSION", None)
    try:
        client.execute(cwd=str(ROOT), env=env)
    finally:
        if manager.has_kernel:
            manager.shutdown_kernel(now=True)
    nbformat.write(notebook, output / "notebook-eseguito.ipynb")
    session = next(p for p in (output / "persistent").iterdir() if p.is_dir())
    receipt = verify_session(session)
    info = json.loads((session / "session.json").read_text())
    comparison = json.loads((session / "predictions/comparison.json").read_text())
    assert info["status"] == "PASSED" and info["images"] == 100 and info["device"] == "cpu"
    assert comparison["mode"] == "exact" and len(comparison["comparisons"]) == 500
    assert all(r["identical_npy"] and r["identical_png"] for r in comparison["comparisons"])
    assert all(c["execution_count"] is not None for c in notebook.cells if c.cell_type == "code")
    restored = restore_session(session, output / "ripristino-verificato")
    for folder in ("code", "bundle", "inputs", "references"):
        for path in (session / folder).rglob("*"):
            if path.is_file():
                assert path.read_bytes() == (restored / path.relative_to(session)).read_bytes()
    result = {"status": "PASSED", "images": 100, "real_jupyter_kernels": 1,
              "all_cells_executed": True, "identical_npy": 500, "identical_png": 500,
              "restored_files_match_saved_session": True, "restored_inference_rerun": False,
              "persistent_files_verified": len(receipt), "session": str(session), "workspace": str(workspace),
              "canonical_reference_overwritten": False, "colab_execution_verified": False,
              "optimizer_updates": 0, "network_training_budget_consumed": 0}
    (output / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
