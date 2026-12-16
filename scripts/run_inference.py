"""Inferenza da RGB e pesi verificati; nessuna opzione di addestramento."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from seaclear.inference import run_inference


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/inference_development.json")
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args()
    result = run_inference(args.config, args.bundle, args.manifest, args.output, args.device)
    print(json.dumps({k: result[k] for k in ("status", "device", "gpu_name", "seconds_total", "optimizer_updates")}, indent=2))
