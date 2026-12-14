"""Registra l'ambiente Python e verifica le dipendenze senza installarle."""

import argparse
from datetime import datetime, timezone
import importlib
import importlib.util
from importlib import metadata
import json
from pathlib import Path
import platform
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    git = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True
    )
    pip_check = subprocess.run(
        [sys.executable, "-m", "pip", "check"], capture_output=True, text=True
    )
    try:
        in_colab = importlib.util.find_spec("google.colab") is not None
    except (ModuleNotFoundError, ValueError):
        in_colab = False
    report = {
        "check": "day1_environment",
        "runtime": "colab" if in_colab else "local",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "commit": git.stdout.strip() if git.returncode == 0 else None,
        "python": platform.python_version(),
        "executable": sys.executable,
        "platform": platform.platform(),
        "cpu": platform.processor(),
        "pip_version": metadata.version("pip"),
        "pip_check": {
            "returncode": pip_check.returncode,
            "output": (pip_check.stdout + pip_check.stderr).strip(),
        },
        "packages": {},
        "runtime_utilities": {},
        "device_check": {},
        "scope": "Dependency imports and tensor allocation only; no model or training.",
    }
    
    # Utilità facoltative in locale: le registriamo per riprodurre le integrazioni Colab.
    for package in ("ipython", "jedi", "parso", "pycocotools"):
        try:
            report["runtime_utilities"][package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            report["runtime_utilities"][package] = None
    for package, module in (
        ("numpy", "numpy"),
        ("Pillow", "PIL"),
        ("torch", "torch"),
        ("torchvision", "torchvision"),
    ):
        result = {"version": None, "import_ok": False}
        try:
            result["version"] = metadata.version(package)
        except metadata.PackageNotFoundError:
            pass
        try:
            importlib.import_module(module)
            result["import_ok"] = True
        except Exception as exc:
            result["error"] = f"{type(exc).__name__}: {exc}"
        report["packages"][package] = result

    if report["packages"]["torch"]["import_ok"]:
        import torch

        try:
            report["device_check"]["cpu_tensor_ok"] = bool(
                (torch.ones(1, device="cpu") + 1).item() == 2
            )
            report["device_check"]["cuda_available"] = torch.cuda.is_available()
            report["device_check"]["torch_cuda_version"] = torch.version.cuda
            if torch.cuda.is_available():
                report["device_check"]["cuda_name"] = torch.cuda.get_device_name(0)
                report["device_check"]["cuda_total_memory_bytes"] = torch.cuda.get_device_properties(0).total_memory
                report["device_check"]["cuda_tensor_ok"] = bool(
                    (torch.ones(1, device="cuda") + 1).item() == 2
                )
        except Exception as exc:
            report["device_check"]["error"] = f"{type(exc).__name__}: {exc}"

    ready = all(p["import_ok"] for p in report["packages"].values())
    ready = ready and report["device_check"].get("cpu_tensor_ok", False)
    ready = ready and pip_check.returncode == 0
    report["status"] = "READY_FOR_SYNTHETIC_CHECK" if ready else "DEPENDENCIES_TO_RESOLVE"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
