"""Verifica i tre export di C e confronta gli indicatori d'incertezza su Slano."""

import argparse
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import numpy as np
from PIL import Image

from evaluate_day6_domains import BASELINE, ROOT, save_json, save_table, verified_file
from review_day5_raw import load_json, read_index, sha256
from seaclear.data import PilotDataset, read_sample, relative_file
from seaclear.evaluate import binary_counts, original_probability, scores
from seaclear.reliability import binary_entropy, coverage_row, rank_uncertainty


VIEWS = ("C_RAW", "C_ENHANCED", "C_MEAN")
INDICATORS = ("entropia", "disaccordo", "combinato")
OPERATING_COVERAGE = .80
COMBINATION_WEIGHT = np.float32(.5)
GEOMETRY = ("original_hw", "resized_hw", "padding_ltrb")
COUNT_FIELDS = ("tp", "fp", "fn", "tn")


def load_inputs(args, dataset, data_hashes):
    received = args.received
    replay = load_json(args.replay / "report.json")
    report = load_json(received / "report.json")
    receipt = load_json(received / "receipt.json")
    best = verified_file(received, "checkpoint_best.pt", receipt)
    if (report["status"] != "PASSED" or replay["status"] != "PASSED"
            or report["method"] != "C_SHARED" or replay["method"] != "C_SHARED"
            or report["synthetic"] or replay["synthetic"] or not replay["prediction_only"]
            or replay["optimizer_updates_this_invocation"] != 0
            or replay["network_training_budget_consumed"] != 0
            or replay["checkpoint_sha256"] != report["checkpoint_sha256"]
            or sha256(best) != report["checkpoint_sha256"]
            or replay["selected_thresholds"] != report["selected_thresholds"]
            or set(report["selected_thresholds"]) != set(VIEWS)
            or report["config"] != replay["config"]
            or any(report["config"][f"package_{k}_sha256"] != v for k, v in data_hashes.items())):
        raise ValueError("Il replay non coincide con la configurazione e il checkpoint C ricevuti.")
    if report["validation_export"]["fusion"] != "float32_probability_mean_at_model_resolution_before_reprojection":
        raise ValueError("Regola della media non corrispondente al contratto.")
    ids = {r["sample_id"] for r in dataset.rows}
    replay_root = relative_file(args.replay, Path(replay["predictions_directory"]).name)
    records = {}
    for view in VIEWS:
        index = read_index(verified_file(received, f"{view}/index.csv", receipt))
        repeat = read_index(replay_root / view / "index.csv")
        geometry = report["validation_export"]["views"][view]["geometry"]
        replay_geometry = replay["validation_export"]["views"][view]["geometry"]
        local = load_json(args.evaluation / view / "metriche.json")
        archived = load_json(verified_file(received, f"evaluation/{view}/metriche.json", receipt))
        if (set(index) != ids or index != repeat or len(set(index.values())) != len(ids)
                or geometry != replay_geometry or len(geometry) != len(ids)
                or {r["sample_id"] for r in geometry} != ids or local != archived
                or local["threshold"] != report["selected_thresholds"][view]):
            raise ValueError(f"Indici, geometria o metriche non corrispondenti per {view}.")
        records[view] = {"index": index, "geometry": {r["sample_id"]: r for r in geometry},
                         "metrics": local, "per_image": {r["sample_id"]: r for r in local["per_image"]}}
    return report, receipt, replay_root, records


def aligned_probabilities(args, receipt, replay_root, records, sample, size):
    sid = sample["sample_id"]
    maps, masks = {}, {}
    for view, view_data in records.items():
        geom = view_data["geometry"][sid]
        if any(geom[k] != sample[k].tolist() for k in GEOMETRY):
            raise ValueError(f"Geometria diversa da quella del manifest: {sid}/{view}.")
        probability_name = f"{view}/{view_data['index'][sid]}"
        mask_name = f"{view}/{geom['mask_path']}"
        files = [verified_file(args.received, name, receipt) for name in (probability_name, mask_name)]
        if any(sha256(relative_file(replay_root, name)) != receipt[name] for name in (probability_name, mask_name)):
            raise ValueError(f"Replay diverso dalla consegna: {sid}/{view}.")
        probability = np.load(files[0], allow_pickle=False)
        if probability.dtype != np.float32 or probability.shape != (size, size):
            raise ValueError(f"Probabilità nel formato inatteso: {sid}/{view}.")
        maps[view] = probability
        masks[view] = files[1]
    if not np.array_equal(maps["C_MEAN"], (maps["C_RAW"] + maps["C_ENHANCED"]) * np.float32(.5)):
        raise ValueError(f"Media float32 non esatta nel letterbox: {sid}.")
    original = {view: original_probability(p, *(sample[k] for k in GEOMETRY), size) for view, p in maps.items()}
    return original, masks


def collect(args, dataset, hashes, receipt, replay_root, records, thresholds):
    parts = {k: [] for k in (*INDICATORS, "error", "debris", "bio")}
    totals = {view: Counter() for view in VIEWS}
    robot_pixels = 0
    for i, row in enumerate(dataset.rows):
        for field in ("path", "mask_path", "valid_path", "bio_path", "robot_path", "conflict_path"):
            verified_file(dataset.root, row[field], hashes)
        sample = dataset[i]
        original, predictions = aligned_probabilities(args, receipt, replay_root, records, sample, dataset.size)
        _, labels = read_sample(dataset.root, row)
        valid = np.asarray(labels["valid"], dtype=bool)
        target = np.asarray(labels["target"], dtype=bool)
        bio = np.asarray(labels["bio"], dtype=bool)
        robot_pixels += int((np.asarray(labels["robot"], dtype=bool) & valid).sum())
        for view, p in original.items():
            predicted = p >= thresholds[view]
            with Image.open(predictions[view]) as mask:
                if mask.mode != "L" or not np.array_equal(np.asarray(mask), predicted):
                    raise ValueError(f"Maschera differente dalla soglia per {sample['sample_id']}/{view}.")
            counts = binary_counts(predicted, target, valid)
            if any(records[view]["per_image"][sample["sample_id"]][k] != v for k, v in counts.items()):
                raise ValueError(f"Conteggi per immagine differenti per {sample['sample_id']}/{view}.")
            totals[view].update(counts)
        mean = original["C_MEAN"][valid]
        entropy = binary_entropy(mean)
        disagreement = np.abs(original["C_RAW"][valid] - original["C_ENHANCED"][valid])
        parts["entropia"].append(entropy)
        parts["disaccordo"].append(disagreement)
        parts["combinato"].append(COMBINATION_WEIGHT * entropy + (np.float32(1) - COMBINATION_WEIGHT) * disagreement)
        parts["error"].append((mean >= thresholds["C_MEAN"]) != target[valid])
        parts["debris"].append(target[valid])
        parts["bio"].append(bio[valid])
    for view in VIEWS:
        if scores(totals[view]) != records[view]["metrics"]["global"]:
            raise ValueError(f"Conteggi globali differenti per {view}.")
    return {k: np.concatenate(arrays) for k, arrays in parts.items()}, robot_pixels


def compare_indicators(data):
    coverages = tuple(i / 100 for i in range(1, 101))
    flags = [data[k] for k in ("error", "debris", "bio")]
    totals = (len(flags[0]), *(int(f.sum()) for f in flags), int((flags[0] & flags[2]).sum()))
    summaries, curves = [], []
    for name in INDICATORS:
        stats, rows, operating = rank_uncertainty(data[name], *flags, coverages, OPERATING_COVERAGE)
        summaries.append({"indicator": name, **stats, **operating})
        curves.extend({"indicator": name, **row} for row in rows)
    prevalence = totals[1] / totals[0]
    random = [coverage_row(c, np.asarray(totals) * c, totals) for c in coverages]
    operating = coverage_row(OPERATING_COVERAGE, np.asarray(totals) * OPERATING_COVERAGE, totals)
    summaries.append({"indicator": "casuale_atteso", "auroc": .5, "average_precision": prevalence,
                      "aurc": prevalence, **operating, "max_retained_score": None})
    curves.extend({"indicator": "casuale_atteso", **row} for row in random)
    return summaries, curves, totals


def plot_curve(path, curves):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.ticker import PercentFormatter

    fig = Figure(figsize=(10.2, 5.2), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot()
    styles = {"entropia": ("Entropia", "#21618c", "-"),
              "disaccordo": ("Disaccordo", "#c76820", "-"),
              "combinato": ("Combinato 50/50", "#20785b", "-"),
              "casuale_atteso": ("Casuale atteso", "#616b77", "--")}
    for name, (label, color, line) in styles.items():
        series = [r for r in curves if r["indicator"] == name]
        ax.plot([r["coverage"] for r in series], [r["risk"] for r in series], label=label,
                color=color, linestyle=line, linewidth=2)
    ax.axvline(OPERATING_COVERAGE, linewidth=1, color="#a6adb5", linestyle=":")
    ax.set(title="Slano · Rischio e copertura di C-MEAN", xlabel="Pixel validi mantenuti",
           ylabel="Pixel errati tra quelli mantenuti")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(color="#e0e5e9", linewidth=.7)
    ax.legend(frameon=False)
    fig.savefig(path, facecolor="white", dpi=170)


def run(args):
    if args.output.exists() or not args.output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova in outputs/.")
    config = load_json(BASELINE)
    manifest, receipt_path = (args.data_root / n for n in ("manifest.csv", "receipt.json"))
    data_hashes = {"manifest": sha256(manifest), "receipt": sha256(receipt_path)}
    frozen = load_json(ROOT / "Documenti/evidenze/emilio/giorno-04-verifica-sviluppo.json")["archive"]
    if data_hashes != {k: frozen[f"{k}_sha256"] for k in data_hashes}:
        raise ValueError("Atteso il pacchetto di sviluppo congelato.")
    dataset = PilotDataset(manifest, split="val", size=config["size"], mean=config["mean"], std=config["std"])
    report, receipt, replay_root, records = load_inputs(args, dataset, data_hashes)
    data, robot_pixels = collect(args, dataset, load_json(receipt_path), receipt, replay_root, records,
                                 report["selected_thresholds"])
    summaries, curves, totals = compare_indicators(data)
    args.output.mkdir(parents=True)
    save_table(args.output / "sintesi.csv", summaries)
    save_table(args.output / "risk-coverage.csv", curves)
    plot_curve(args.output / "risk-coverage.png", curves)
    comparison = [{"method": view, "threshold": report["selected_thresholds"][view],
                   **records[view]["metrics"]["global"],
                   "negative_groups": records[view]["metrics"]["negative_groups"]} for view in VIEWS]
    save_json(args.output / "rapporto.json",
              {"status": "PASSED", "site": "Slano", "images": len(dataset), "data_sha256": data_hashes,
               "checkpoint_sha256": report["checkpoint_sha256"], "best_epoch": report["training"]["best_epoch"],
               "identical_npy_on_replay": len(dataset) * len(VIEWS),
               "identical_png_on_replay": len(dataset) * len(VIEWS), "exact_mean_images": len(dataset),
               "methods": comparison, "reference": "C_MEAN", "reference_threshold": report["selected_thresholds"]["C_MEAN"],
               "valid_pixels": totals[0], "error_pixels": totals[1], "debris_pixels": totals[2],
               "bio_pixels": totals[3], "bio_error_pixels": totals[4], "robot_pixels": robot_pixels,
               "uncertainty_weight_entropy": float(COMBINATION_WEIGHT), "operating_target_coverage": OPERATING_COVERAGE,
               "ranking_ties": "expected_random_order_within_equal_scores",
               "operating_threshold_rule": "retain_scores_less_than_or_equal_to_cutoff",
               "indicators": summaries, "analysis_source_sha256": sha256(Path(__file__)),
               "reliability_source_sha256": sha256(ROOT / "src/seaclear/reliability.py"),
               "versions": {p: version(p) for p in ("numpy", "pillow", "pycocotools", "matplotlib")},
               "optimizer_updates": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data-root", "received", "replay", "evaluation", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
