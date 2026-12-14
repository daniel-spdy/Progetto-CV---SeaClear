"""Verifica le celle nel percorso locale, senza attestare esecuzioni Colab o CUDA."""

import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path,
                        default=Path("outputs/verifiche/notebook-colab-locale.json"))
    args = parser.parse_args()
    notebook_path = ROOT / "notebooks/seaclear_colab.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    report = {
        "kind": "local_notebook_validation", "status": "RUNNING",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "notebook_sha256": hashlib.sha256(notebook_path.read_bytes()).hexdigest(),
        "colab_execution_verified": False, "cuda_execution_verified": False,
        "limits": "Local CPU, local persistence and cell syntax only; no Colab/Drive execution.",
    }
    output = ROOT / args.report
    output.parent.mkdir(parents=True, exist_ok=True)
    transcript = io.StringIO()
    try:
        if notebook["nbformat"] != 4:
            raise ValueError("Expected notebook format 4.")
        cells = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
        for index, source in enumerate(cells):
            compile(source, f"cell-{index}", "exec")
        report["compiled_cells"] = len(cells)
        namespace = {"__name__": "__notebook_validation__"}
        with redirect_stdout(transcript):
            for index, source in enumerate(cells):
                exec(compile(source, f"cell-{index}", "exec"), namespace)
                if index == 0:
                    if namespace["IN_COLAB"]:
                        raise RuntimeError("Run this validator locally, not in Colab.")
                    namespace["PROJECT_DIR"] = ROOT
            session = namespace["SESSION"]
            if session["status"] != "LOCAL_CHECK_PASSED":
                raise RuntimeError("Unexpected local notebook status: " + session["status"])
            
            # Proviamo la rilettura facoltativa con l'ID salvato, come dopo un riavvio.
            namespace["PREVIOUS_RUN_ID"] = namespace["RUN_ID"]
            reread_source = "\n".join(cells[-1].splitlines()[1:])
            exec(compile(reread_source, "reread-persistent-session", "exec"), namespace)

        synthetic = namespace["synthetic"]
        reference = json.loads((ROOT / "Documenti/evidenze/daniel/giorno-01-batch-sintetico.json").read_text(encoding="utf-8"))
        loss_differences = {key: abs(value - reference["loss"][key])
                            for key, value in synthetic["loss"].items()}
        if any(value > 1e-6 for value in loss_differences.values()):
            raise RuntimeError("CPU loss differs from the day-1 reference by more than 1e-6.")
        cuda_negative_check = "not_run_cuda_available"
        if not namespace["environment"]["device_check"].get("cuda_available"):
            negative_config = dict(namespace["config"], device="cuda")
            negative_path = ROOT / "outputs/verifiche/cuda-unavailable-config.json"
            negative_path.parent.mkdir(parents=True, exist_ok=True)
            negative_path.write_text(json.dumps(negative_config), encoding="utf-8")
            negative_report = negative_path.with_name("cuda-unavailable-report.json")
            process = subprocess.run(
                [sys.executable, str(ROOT / "scripts/check_synthetic.py"),
                 "--config", str(negative_path), "--report", str(negative_report)],
                cwd=ROOT, capture_output=True, text=True,
            )
            failure = json.loads(negative_report.read_text(encoding="utf-8"))
            if process.returncode == 0 or failure["status"] != "FAILED" or "CUDA requested but unavailable" not in failure["error"]:
                raise RuntimeError("Explicit CUDA request silently fell back or failed for another reason.")
            cuda_negative_check = "passed_no_silent_cpu_fallback"
        receipt = json.loads((namespace["RUN_DIR"] / "persistence.json").read_text(encoding="utf-8"))
        report.update({
            "status": "PASSED", "executed_cells": len(cells),
            "session": namespace["RUN_DIR"].relative_to(ROOT).as_posix() + "/session.json",
            "device": synthetic["logits_device"], "loss_difference_from_day1": loss_differences,
            "local_persistence_hashes_verified": len(receipt["files_sha256"]),
            "local_reread_passed": True, "archive_sha256": namespace["digest"],
            "cuda_unavailable_request": cuda_negative_check,
            "source_sha256": session["source_sha256"],
        })
    except Exception as exc:
        report["status"] = "FAILED"
        report["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        log_path = output.with_suffix(".log")
        log_path.write_text(transcript.getvalue(), encoding="utf-8")
        report["log"] = log_path.relative_to(ROOT).as_posix() if log_path.is_relative_to(ROOT) else str(log_path)
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"{report['status']}: {output}")


if __name__ == "__main__":
    main()
