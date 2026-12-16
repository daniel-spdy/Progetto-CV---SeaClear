"""Esegue il notebook in due kernel CPU reali e verifica la ripartenza persistente.

La prova locale non attesta Colab o CUDA. Verifica anche rifiuti di pesi
alterati, input test, sovrascrittura e richiesta CUDA senza dispositivo.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
from prepare_inference import prepare
from inference_session import verify_session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("outputs/giorno-10-notebook-verifica"))
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    output.mkdir(parents=True)
    workspace = prepare(output / "workspace")
    assert not list((workspace / "inputs").rglob("*.png"))
    assert not any("checkpoint_last" in p.name or p.name == "initialization.pt" for p in workspace.rglob("*"))
    kernels = output / "kernels/seaclear-inference"
    kernels.mkdir(parents=True)
    (kernels / "kernel.json").write_text(json.dumps({"argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                                                  "display_name": "SeaClear verifica isolata", "language": "python"}), encoding="utf-8")
    persistent = output / "persistent"
    sessions = []
    for i in range(2):
        notebook = nbformat.read(ROOT / "notebooks/seaclear_inferenza.ipynb", as_version=4)
        nbformat.validate(notebook)
        manager = KernelManager(kernel_name="seaclear-inference", kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels.parent)]))
        client = NotebookClient(notebook, km=manager, timeout=300, allow_errors=False)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", SEACLEAR_DEVICE="cpu",
                   SEACLEAR_PERSISTENT_ROOT=str(persistent))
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
        executed = output / f"notebook-eseguito-{i+1}.ipynb"
        nbformat.write(notebook, executed)
        dirs = sorted([p for p in persistent.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
        session = dirs[-1]
        info = json.loads((session / "session.json").read_text())
        assert info["status"] == "PASSED" and info["comparison_mode"] == "exact" and not info["colab_execution_verified"]
        verify_session(session)
        comparison = json.loads((session / "predictions/comparison.json").read_text())
        assert len(comparison["comparisons"]) == 20 and all(r["identical_npy"] and r["identical_png"] for r in comparison["comparisons"])
        assert all(cell["execution_count"] is not None for cell in notebook.cells if cell.cell_type == "code")
        sessions.append(session)
        print(f"Kernel {i+1}: notebook completato, 20 NPY/PNG identici, persistenza riletta.", flush=True)
    assert sessions[0] != sessions[1]
    code = workspace / "code"
    base = [sys.executable, str(code / "scripts/run_inference.py"), "--bundle", str(workspace / "bundle"),
            "--manifest", str(workspace / "inputs/manifest.csv")]
    checks = {}

    def rejected(name, argv, expected):
        p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=code)
        (output / (name + ".log")).write_text(p.stdout + p.stderr, encoding="utf-8")
        assert p.returncode != 0 and expected in p.stderr, (name, p.stderr)
        checks[name] = True

    rejected("sovrascrittura", base + ["--output", str(workspace / "predictions")], "nuova cartella")
    rejected("training-assente", base + ["--output", str(output / "non-training"), "--train"], "unrecognized arguments")
    import torch
    if not torch.cuda.is_available():
        rejected("cuda-non-disponibile", base + ["--output", str(output / "non-cuda"), "--device", "cuda"], "CUDA richiesta ma non disponibile")
    # La sostituzione intenzionale di un peso deve fallire prima del caricamento.
    corrupted = output / "bundle-alterato"
    shutil.copytree(workspace / "bundle", corrupted)
    weight = corrupted / "A_RAW.pt"
    data = bytearray(weight.read_bytes())
    data[-1] ^= 1
    weight.write_bytes(data)
    bad = [sys.executable, str(code / "scripts/run_inference.py"), "--bundle", str(corrupted),
           "--manifest", str(workspace / "inputs/manifest.csv"), "--output", str(output / "non-pesi")]
    rejected("pesi-alterati", bad, "Bundle alterato")
    # L'etichetta amministrativa test deve bloccare il profilo di sviluppo.
    import csv
    with (workspace / "inputs/manifest.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    rows[0]["site"], rows[0]["split"] = "Lokrum", "test"
    changed = workspace / "inputs/test-rifiutato.csv"
    with changed.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    rejected("test-rifiutato", [sys.executable, str(code / "scripts/run_inference.py"), "--bundle", str(workspace / "bundle"),
                               "--manifest", str(changed), "--output", str(output / "non-test")], "non autorizza Lokrum")
    changed.unlink()
    # La conversione CRLF di Git non deve invalidare valori JSON identici.
    cfg = workspace / "code/configs/inference_development.json"
    converted = output / "config-CRLF.json"
    converted.write_bytes(cfg.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    p = subprocess.run(base + ["--config", str(converted), "--output", str(output / "verifica-CRLF"), "--device", "cpu"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=code)
    assert p.returncode == 0, p.stderr
    checks["config_JSON_identica_con_CRLF"] = True
    isolated = json.loads((output / "verifica-CRLF/report.json").read_text())
    assert Path(isolated["source_directory"]) == workspace / "code/src/seaclear"
    checks["import_sorgenti_da_copia_isolata"] = True
    result = {"status": "PASSED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "responsible": "Daniel Spedicato", "artifacts": output.relative_to(ROOT).as_posix(),
              "real_jupyter_kernels": 2, "kernel_python": sys.executable,
              "all_cells_executed_twice": True, "fresh_kernel_restore_verified": True,
              "methods": ["A_RAW", "B_ENHANCED", "C_RAW", "C_ENHANCED", "C_MEAN"], "images": 4,
              "identical_probability_maps_per_execution": 20, "identical_masks_per_execution": 20,
              "negative_checks": checks, "sessions": [str(p) for p in sessions],
              "input_ground_truth_present": False, "training_state_or_initialization_required": False,
              "colab_execution_verified": False, "cuda_execution_verified": False,
              "optimizer_updates": 0, "network_training_budget_consumed": 0}
    (output / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
