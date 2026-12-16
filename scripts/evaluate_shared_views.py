"""Valuta i tre indici C con le funzioni gia condivise di Emilio.

L'adattatore conserva i veri nomi C nelle tabelle e non cambia i formati del
valutatore: la sua interfaccia a riga di comando elenca ancora soltanto A/B.
"""

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from evaluate_day6_domains import ROOT, run as domains
from evaluate_pilot import run as pixels


def prediction_index(run, report, view):
    """Usa gli indici del pacchetto ricevuto oppure quelli della corsa locale.

    I percorsi originali nel rapporto restano provenienza: chi riceve lo ZIP
    non deve ricreare la cartella di lavoro privata di Daniel.
    """
    bundled = run / view / "index.csv"
    if bundled.exists():
        receipt = json.loads((run / "receipt.json").read_text(encoding="utf-8"))
        if hashlib.sha256(bundled.read_bytes()).hexdigest() != receipt[view + "/index.csv"]:
            raise ValueError("Indice ricevuto diverso dalla ricevuta: " + view)
        return bundled
    return ROOT / report["validation_export"]["views"][view]["index"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("outputs/C-shared-p12-cpu-v1-seed42"))
    parser.add_argument("--data-root", type=Path, default=Path("outputs/sviluppo-ricevuto"))
    parser.add_argument("--output", type=Path, default=Path("outputs/C-shared-p12-cpu-v1-seed42-valutazione-finale"))
    args = parser.parse_args()
    root = ROOT / args.data_root
    output = ROOT / args.output
    if output.exists() or not output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova dentro outputs/.")
    report = json.loads((ROOT / args.run / "report.json").read_text(encoding="utf-8"))
    if report["status"] != "PASSED" or report["method"] != "C_SHARED":
        raise ValueError("Serve un rapporto C valido.")
    output.mkdir(parents=True)
    for view, threshold in report["selected_thresholds"].items():
        index = prediction_index(ROOT / args.run, report, view)
        pixels(SimpleNamespace(root=root, predictions_index=index, output=output / view,
                               size=report["config"]["size"], threshold=threshold))
        domains(SimpleNamespace(data_root=root, command="evaluate", method=view, threshold=threshold,
                                predictions_index=index, bands=ROOT / "configs/p12_size_bands.json",
                                output=output / (view + "-domini")))
        print("Valutazione pixel e domini completata: " + view, flush=True)


if __name__ == "__main__":
    main()
