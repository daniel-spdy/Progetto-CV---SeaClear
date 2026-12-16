"""Verifica A RAW su Slano e rigenera tabella, figura e rapporto del giorno 5."""

import argparse
from collections import Counter
import csv
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from seaclear.data import PilotDataset, read_sample, relative_file
from seaclear.evaluate import binary_counts, original_probability, scores


COUNT_FIELDS = ("tp", "fp", "fn", "tn")
EXAMPLE_ID = "seaclear_04371"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_hand_examples():
    cases = (
        ("misti_e_ignorati", [[.50, .8, .2, .1], [.9, .2, .9, .8]],
         [[1, 0, 1, 0], [1, 0, 0, 0]], [[1, 1, 1, 1], [1, 1, 0, 0]],
         (2, 1, 1, 2), (1 / 2, 2 / 3, 2 / 3, 2 / 3)),
        ("predizione_vuota", [[.1, .2], [.3, .4]], [[1, 0], [0, 0]], [[1, 1], [1, 1]],
         (0, 0, 1, 3), (0, 0, None, 0)),
        ("target_e_predizione_vuoti", [[.2, .1]], [[0, 0]], [[1, 1]],
         (0, 0, 0, 2), (None, None, None, None)),
        ("tutti_ignorati", [[.8, .2]], [[0, 1]], [[0, 0]],
         (0, 0, 0, 0), (None, None, None, None)),
    )
    results = {}
    metric_fields = ("iou", "dice", "precision", "recall")
    for label, probability, target, valid, expected_counts, expected_metrics in cases:
        actual = binary_counts(probability, target, valid)
        reported = scores(actual)
        if tuple(actual[k] for k in COUNT_FIELDS) != expected_counts or tuple(
                reported[k] for k in metric_fields) != expected_metrics:
            raise ValueError(f"Il calcolo diverge dall'esempio manuale {label}.")
        results[label] = reported
    pooled = {k: results["misti_e_ignorati"][k] + results["predizione_vuota"][k] for k in COUNT_FIELDS}
    if scores(pooled)["iou"] != 2 / 5:
        raise ValueError("IoU aggregata diversa da 2/5.")
    results["aggregazione_primi_due"] = {**scores(pooled), "mean_image_iou": 1 / 4}
    return results


def read_index(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {row["sample_id"]: row["probability_path"] for row in rows}
    if len(result) != len(rows):
        raise ValueError("L'indice contiene ID ripetuti.")
    return result


def aggregate_masks(dataset, received, replay, evaluated, threshold, checkpoint_sha):
    provided = read_index(received / "index.csv")
    replay_report = load_json(replay / "report.json")
    repeat_root = relative_file(replay, Path(replay_report["predictions_directory"]).name)
    repeated = read_index(repeat_root / "index.csv")
    each = {r["sample_id"]: r for r in evaluated["per_image"]}
    ids = {row["sample_id"] for row in dataset.rows}
    if (len(ids) != 50 or set(provided) != ids or set(repeated) != ids or set(each) != ids
            or replay_report["status"] != "PASSED" or replay_report["synthetic"]
            or replay_report["checkpoint_sha256"] != checkpoint_sha
            or replay_report["optimizer_updates_this_invocation"] != 0
            or replay_report["network_training_budget_consumed"] != 0
            or replay_report["validation_export"]["threshold"] != threshold):
        raise ValueError("Indice o provenienza della nuova inferenza non corrispondenti.")
    total = Counter()
    negatives = {g: Counter() for g in ("bio", "robot")}
    whole_image_pixels = predicted_positive = 0
    for row, sample in zip(dataset.rows, dataset):
        sid = row["sample_id"]
        probability_path = relative_file(received, provided[sid])
        mask_path = f"masks/{sid}.png"
        if (sha256(probability_path) != sha256(relative_file(repeat_root, repeated[sid]))
                or sha256(received / mask_path) != sha256(repeat_root / mask_path)):
            raise ValueError(f"Nuova inferenza differente per {sid}.")
        rgb, images = read_sample(dataset.root, row)
        with Image.open(received / mask_path) as stored:
            if stored.mode != "L" or stored.size != rgb.size:
                raise ValueError(f"Geometria della predizione non valida per {sid}.")
            prediction = np.asarray(stored)
        maps = np.load(probability_path, allow_pickle=False)
        if maps.dtype != np.float32 or maps.shape != (dataset.size, dataset.size):
            raise ValueError(f"Formato delle probabilità non valido per {sid}.")
        probability = original_probability(maps, sample["original_hw"], sample["resized_hw"],
                                           sample["padding_ltrb"], dataset.size)
        if not np.array_equal(prediction, probability >= threshold):
            raise ValueError(f"La maschera non coincide con la probabilità riproiettata per {sid}.")
        valid = np.asarray(images["valid"], dtype=bool)
        # Codifica (target, predizione) come 0, 1, 2, 3: TN, FP, FN, TP.
        joint = 2 * np.asarray(images["target"])[valid] + prediction[valid]
        tn, fp, fn, tp = map(int, np.bincount(joint, minlength=4))
        counts = dict(zip(COUNT_FIELDS, (tp, fp, fn, tn)))
        if any(each[sid][key] != value for key, value in counts.items()):
            raise ValueError(f"Conteggi per immagine discordanti per {sid}.")
        total.update(counts)
        for group, values in negatives.items():
            support = np.asarray(images[group], dtype=bool) & valid
            values.update(denominator=int(support.sum()), fp=int(prediction[support].sum()))
        whole_image_pixels += prediction.size
        predicted_positive += int(prediction.sum())
    return total, negatives, whole_image_pixels, predicted_positive


def comparison_row(method, threshold, metrics, negatives):
    row = {"method": method, "threshold": threshold, **metrics}
    for group, values in negatives.items():
        fp, support = values["fp"], values["denominator"]
        row.update({f"{group}_fp": fp, f"{group}_valid": support,
                    f"{group}_fp_rate": fp / support if support else None})
    return row


def draw_summary(output, comparison, panel_path, samples):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.ticker import FuncFormatter, MultipleLocator

    reference, raw = comparison
    figure = Figure(figsize=(10.8, 6.4), layout="constrained")
    FigureCanvasAgg(figure)
    figure.get_layout_engine().set(w_pad=.17, h_pad=.10)
    grid = figure.add_gridspec(3, 2, height_ratios=(1, 1.05, .09))
    support = f"{raw['valid_pixels']:,}".replace(",", ".")
    figure.suptitle(f"A RAW su Slano · {samples} immagini e {support} pixel validi",
                   fontsize=16, fontweight="bold")
    threshold = f"{raw['threshold']:.2f}".replace(".", ",")
    labels = ["Tutto rifiuto", f"A RAW · soglia {threshold}"]
    colors = ["#677682", "#0b747c"]
    ax = figure.add_subplot(grid[0, 0])
    iou = np.array([reference["iou"], raw["iou"]]) * 100
    ax.scatter(iou, (1, 0), s=65, color=colors, zorder=3)
    ax.set_title("IoU dei rifiuti sui pixel validi", loc="left")
    ax.set_xlim(93.7, 94.12)
    ax.xaxis.set_major_locator(MultipleLocator(0.1))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.1f}%".replace(".", ",")))
    for pos, value in zip((1, 0), iou):
        ax.annotate(f"{value:.3f}%".replace(".", ","), (value, pos),
                    xytext=(7, 0), textcoords="offset points", va="center")

    bio = figure.add_subplot(grid[0, 1])
    fpr = np.array([reference["bio_fp_rate"], raw["bio_fp_rate"]]) * 100
    bio.barh((1, 0), fpr, height=.42, color=colors, zorder=3)
    bio.set_title("Pixel bio validi predetti come rifiuto", loc="left")
    bio.set_xlim(0, 119)
    bio.set_xticks((0, 25, 50, 75, 100), labels=("0%", "25%", "50%", "75%", "100%"))
    for pos, value in zip((1, 0), fpr):
        bio.text(value + 1.5, pos, f"{value:.2f}%".replace(".", ","), va="center")
    for axis in (ax, bio):
        axis.set_ylim(-0.45, 1.45)
        axis.set_yticks((1, 0), labels=labels)
        axis.grid(axis="x", color="#dce4e8")
        axis.tick_params(axis="both", length=0)
        for spine in axis.spines.values():
            spine.set_visible(False)

    panel = figure.add_subplot(grid[1, :])
    with Image.open(panel_path) as image:
        panel.imshow(np.asarray(image)[60:])
    panel.set_title(f"{EXAMPLE_ID} · RGB | riferimento valido | predizione completa",
                    loc="left", fontsize=11, pad=9)
    panel.set_axis_off()
    legend = figure.add_subplot(grid[2, :])
    legend.text(.5, .5, "Arancio · rifiuti     Verde · negativi annotati     Grigio · ignorati     Nero · predetti negativi",
                ha="center", va="center", fontsize=9, color="#3f4a54")
    legend.set_axis_off()
    figure.savefig(output, dpi=165, facecolor="white")


def run(args):
    if args.output.exists() or not args.output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova in outputs/.")
    manifest = args.data_root / "manifest.csv"
    report = load_json(args.received / "report.json")
    training = report["training"]
    threshold = training["selected_threshold"]
    size = report["config"]["size"]
    dataset = PilotDataset(manifest, split="val", size=size)
    evaluated = load_json(args.evaluation / "metriche.json")
    checkpoint_sha = sha256(args.received / "checkpoint_best.pt")
    if (report["status"] != "PASSED" or report["synthetic"] or report["method"] != "A_RAW"
            or evaluated != load_json(args.received / "evaluation/metriche.json")
            or evaluated["threshold"] != threshold or evaluated["size"] != size
            or evaluated["manifest_sha256"] != sha256(manifest)
            or checkpoint_sha != report["checkpoint_sha256"]):
        raise ValueError("Il ricalcolo non coincide con la consegna o i dati verificati.")
    hand = verify_hand_examples()
    counts, negatives, pixels, predicted_positive = aggregate_masks(
        dataset, args.received, args.replay, evaluated, threshold, checkpoint_sha)
    raw_metrics = scores(counts)
    raw = comparison_row("A_RAW", threshold, raw_metrics, negatives)
    if (raw_metrics != evaluated["global"] or any(
            (raw[f"{g}_fp"], raw[f"{g}_valid"], raw[f"{g}_fp_rate"])
            != (n["fp"], n["denominator"], n["fp_rate"])
            for g, n in evaluated["negative_groups"].items())):
        raise ValueError("Il conteggio indipendente delle maschere diverge dal valutatore.")
    reference = comparison_row("tutto_rifiuto", None, scores(
        {"tp": counts["tp"] + counts["fn"], "fp": counts["fp"] + counts["tn"], "fn": 0, "tn": 0}),
        {g: {"fp": n["denominator"], "denominator": n["denominator"]} for g, n in negatives.items()})

    args.output.mkdir(parents=True)
    with (args.output / "tabella-slano.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(raw))
        writer.writeheader()
        writer.writerows((reference, raw))
    draw_summary(args.output / "figura-slano.png", (reference, raw), args.evaluation / f"{EXAMPLE_ID}.jpg", len(dataset))
    evidence = {"status": "PASSED", "run_id": report["run_id"], "split": "val",
                "site": "Slano", "samples": len(dataset), "completed_epochs": training["completed_epochs"],
                "selected_epoch": training["best_epoch"], "iou_selected_epoch_at_0_5": training["best_iou_at_0_5"],
                "checkpoint_sha256": checkpoint_sha, "development_manifest_sha256": sha256(manifest),
                "evaluation_sha256": sha256(args.evaluation / "metriche.json"),
                "prediction_index_sha256": evaluated["prediction_index_sha256"],
                "analysis_script_sha256": sha256(Path(__file__)),
                "python": sys.version.split()[0],
                "analysis_versions": {p: version(p) for p in ("numpy", "pillow", "pycocotools", "matplotlib")},
                "identical_npy_on_replay": len(dataset), "identical_png_on_replay": len(dataset),
                "per_image_counts_confirmed": len(dataset), "optimizer_updates": 0,
                "full_frame_pixels": pixels, "full_frame_predicted_debris": predicted_positive,
                "full_frame_predicted_debris_rate": predicted_positive / pixels,
                "comparison": [reference, raw], "iou_gain_percentage_points": 100 * (raw["iou"] - reference["iou"]),
                "manual_checks": hand, "qualitative_panel_id": EXAMPLE_ID}
    (args.output / "report.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ("status", "samples", "identical_npy_on_replay", "identical_png_on_replay",
                                               "comparison", "iou_gain_percentage_points")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data-root", "received", "replay", "evaluation", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
