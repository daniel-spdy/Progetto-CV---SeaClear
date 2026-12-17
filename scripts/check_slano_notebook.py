"""Esegue il notebook Slano completo in due kernel CPU nuovi, con ripresa.

La prova usa 50 RGB, tre migliori checkpoint e cinque uscite. Non richiede
lo stato del trainer e confronta 250 probabilita e maschere per esecuzione.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
from inference_session import verify_session
from prepare_slano import prepare_full

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    output.mkdir(parents=True)
    workspace = prepare_full(output / "workspace")
    assert not list((workspace / "inputs").rglob("*.png"))
    assert not any(p.name in {"initialization.pt", "checkpoint_last.pt"} for p in workspace.rglob("*"))
    kernels = output / "kernels/seaclear-slano"
    kernels.mkdir(parents=True)
    (kernels / "kernel.json").write_text(json.dumps({"argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
         "display_name": "SeaClear Slano completo", "language": "python"}), encoding="utf-8")
    persistent = output / "persistent"
    sessions = []
    for i in range(2):
        notebook = nbformat.read(ROOT / "notebooks/seaclear_slano.ipynb", as_version=4)
        nbformat.validate(notebook)
        manager = KernelManager(kernel_name="seaclear-slano", kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels.parent)]))
        client = NotebookClient(notebook, km=manager, timeout=900, allow_errors=False)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", SEACLEAR_DEVICE="cpu", SEACLEAR_PERSISTENT_ROOT=str(persistent))
        env.pop("SEACLEAR_INFERENCE_WORKSPACE", None)
        env.pop("SEACLEAR_PREVIOUS_SESSION", None)
        if i == 0:
            env["SEACLEAR_INFERENCE_WORKSPACE"] = str(workspace)
        else:
            env["SEACLEAR_PREVIOUS_SESSION"] = str(sessions[0])
        try:
            client.execute(cwd=str(ROOT), env=env)
        finally:
            if manager.has_kernel:
                manager.shutdown_kernel(now=True)
        nbformat.write(notebook, output / f"notebook-eseguito-{i+1}.ipynb")
        session = max((p for p in persistent.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime)
        verify_session(session)
        info = json.loads((session / "session.json").read_text())
        comparison = json.loads((session / "predictions/comparison.json").read_text())
        assert info["status"] == "PASSED" and info["device"] == "cpu" and info["images"] == 50
        assert info["comparison_mode"] == "exact" and not info["colab_execution_verified"]
        assert len(comparison["comparisons"]) == 250
        assert all(r["identical_npy"] and r["identical_png"] for r in comparison["comparisons"])
        assert all(c["execution_count"] is not None for c in notebook.cells if c.cell_type == "code")
        sessions.append(session)
        print(f"Kernel {i+1}: tutti i 50 Slano, 250 NPY e PNG identici; persistenza verificata.", flush=True)
    assert sessions[0] != sessions[1]
    # Le due sessioni devono usare lo stesso insieme ordinato, senza duplicazioni.
    assert (sessions[0] / "inputs/manifest.csv").read_bytes() == (sessions[1] / "inputs/manifest.csv").read_bytes()
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "real_jupyter_kernels": 2, "all_cells_executed_twice": True, "fresh_kernel_restore_verified": True,
              "images": 50, "methods": ["A_RAW", "B_ENHANCED", "C_RAW", "C_ENHANCED", "C_MEAN"],
              "identical_probability_maps_per_execution": 250, "identical_masks_per_execution": 250,
              "sessions": [str(p) for p in sessions], "workspace": str(workspace),
              "colab_execution_verified": False, "optimizer_updates": 0,
              "network_training_budget_consumed": 0, "lokrum_images_used": 0}
    (output / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
