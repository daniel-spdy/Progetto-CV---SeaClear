"""Incrocia A/B, misura le transizioni sui pixel validi e rigenera la galleria Slano."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from evaluate_day6_domains import BASELINE, ROOT, save_json, save_table, verified_file
from review_day5_raw import load_json, read_index, sha256
from seaclear.data import PilotDataset, read_sample, relative_file
from seaclear.enhancement import enhance_rgb, load_recipe
from seaclear.evaluate import binary_counts, original_probability, scores


COUNT_FIELDS = ("tp", "fp", "fn", "tn")
STATE_KEYS = ("neither", "b_only", "a_only", "both")
COLORS = ((80, 90, 100), (243, 163, 57), (55, 162, 134), (226, 75, 120), (99, 169, 241))


def load_run(root, method, ids, data_hashes):
    report = load_json(root / "report.json")
    receipt = load_json(root / "receipt.json")
    index = read_index(verified_file(root, "index.csv", receipt))
    metrics = load_json(verified_file(root, "evaluation/metriche.json", receipt))
    images = {r["sample_id"]: r for r in metrics["per_image"]}
    geometry = {r["sample_id"]: r for r in report["validation_export"]["geometry"]}
    cfg = report["config"]
    threshold = report["training"]["selected_threshold"]
    if (report["status"] != "PASSED" or report["method"] != method
            or report["synthetic"] or set(index) != ids or len(set(index.values())) != len(ids)
            or set(images) != ids or len(metrics["per_image"]) != len(ids)
            or set(geometry) != ids or metrics["threshold"] != threshold
            or report["validation_export"]["threshold"] != threshold
            or cfg["package_manifest_sha256"] != data_hashes["manifest"]
            or cfg["package_receipt_sha256"] != data_hashes["receipt"]
            or metrics["manifest_sha256"] != data_hashes["manifest"]
            or metrics["prediction_index_sha256"] != sha256(root / "index.csv")):
        raise ValueError(f"Indici, supporti o provenienza non corrispondenti per {method}.")
    return {"root": root, "index": index, "geometry": geometry, "images": images,
            "receipt": receipt, "metrics": metrics, "threshold": threshold, "report": report}


def prediction(run, sample, sid, size):
    root = run["root"]
    geom = run["geometry"][sid]
    fields = ("original_hw", "resized_hw", "padding_ltrb")
    if any(geom[k] != sample[k].tolist() for k in fields):
        raise ValueError(f"Geometria dell'output diversa da quella comune per {sid}.")
    probability = verified_file(root, run["index"][sid], run["receipt"])
    mask = verified_file(root, geom["mask_path"], run["receipt"])
    if run["images"][sid]["probability_sha256"] != run["receipt"][run["index"][sid]]:
        raise ValueError(f"Probabilità diversa da quella misurata nella consegna per {sid}.")
    prob = np.load(probability, allow_pickle=False)
    if prob.shape != (size, size) or prob.dtype != np.float32:
        raise ValueError(f"Attesa probabilità float32 nel letterbox per {sid}.")
    pred = original_probability(prob, *(sample[k] for k in fields), size) >= run["threshold"]
    with Image.open(mask) as png:
        if png.mode != "L" or not np.array_equal(np.asarray(png), pred):
            raise ValueError(f"Maschera esportata diversa dalle probabilità per {sid}.")
    return pred


def transitions(a, b, support):
    states = 2 * a[support].astype(np.uint8) + b[support]
    return dict(zip(STATE_KEYS, map(int, np.bincount(states, minlength=4))))


def select_cases(frames):
    rules = (("Errore bio comune", "bio_both", lambda r: True),
             ("Negativi bio corretti solo da A", "bio_b_only", lambda r: True),
             ("Rifiuti recuperati da B", "debris_b_only", lambda r: r["bio_support"] > 0),
             ("Paralenz con soli rifiuti validi", "debris_b_only",
              lambda r: r["camera"] == "Paralenz Vaquita" and r["bio_support"] == r["robot_support"] == 0))
    cases = []
    chosen = set()
    for label, key, eligible in rules:
        match = min((r for r in frames if r["sample_id"] not in chosen and r[key] > 0 and eligible(r)),
                    key=lambda r: (-r[key], r["sample_id"]), default=None)
        if match:
            chosen.add(match["sample_id"])
            cases.append({"reason": label, **match})
    return cases


def state_image(target, valid, pred=None):
    state = np.zeros(target.shape, dtype=np.uint8)
    state[valid & target] = 1
    state[valid & ~target] = 2
    if pred is not None:
        state[valid & ~target & pred] = 3
        state[valid & target & ~pred] = 4
    return Image.fromarray(np.asarray(COLORS, dtype=np.uint8)[state])


def gallery(path, dataset, runs, cases):
    width, height, margin, gap = 324, 182, 26, 12
    box = 234
    sheet = Image.new("RGB", (2 * margin + 5 * width + 4 * gap, 138 + box * len(cases)), "#ffffff")
    draw = ImageDraw.Draw(sheet)
    font = {n: ImageFont.load_default(size=n) for n in (16, 20, 32)}
    draw.text((margin, 14), "Slano · Dove cambiano gli errori tra A RAW e B Enhanced", font=font[32], fill="#172736")
    for i, label in enumerate(("RGB originale", "RGB corretto", "Riferimento", "A RAW", "B Enhanced")):
        draw.text((margin + i * (width + gap), 61), label, font=font[20], fill="#172736")
    recipe = load_recipe(ROOT / "configs/enhancement_wb_clahe.json")
    by_id = {r["sample_id"]: i for i, r in enumerate(dataset.rows)}
    for n, case in enumerate(cases):
        i = by_id[case["sample_id"]]
        sid = case["sample_id"]
        row, sample = dataset.rows[i], dataset[i]
        rgb, images = read_sample(dataset.root, row)
        target, valid = (np.asarray(images[k], dtype=bool) for k in ("target", "valid"))
        enhanced, _ = enhance_rgb(np.asarray(rgb), recipe)
        preds = [prediction(r, sample, sid, dataset.size) for r in runs]
        views = (rgb, Image.fromarray(enhanced), state_image(target, valid),
                 *(state_image(target, valid, pred) for pred in preds))
        y = 93 + n * box
        header = f"{sid} · {case['reason']} · {case['camera']}"
        details = (f"FP bio A {case['bio_both'] + case['bio_a_only']:,} / B {case['bio_both'] + case['bio_b_only']:,}"
                   f"  |  pixel bio validi {case['bio_support']:,}  |  FN rifiuti A {case['a_fn']:,} / B {case['b_fn']:,}")
        draw.text((margin, y), header, font=font[20], fill="#172736")
        draw.text((margin + 720, y + 3), details.replace(",", "."), font=font[16], fill="#465766")
        for col, view in enumerate(views):
            sampling = Image.Resampling.BILINEAR if col < 2 else Image.Resampling.NEAREST
            sheet.paste(view.resize((width, height), sampling), (margin + col * (width + gap), y + 31))
    for i, label in enumerate(("Ignorato", "Rifiuto corretto / annotato", "Negativo corretto / annotato",
                               "Falso positivo", "Falso negativo")):
        x, y = margin + i * (width + gap), sheet.height - 34
        draw.rectangle((x, y, x + 17, y + 17), fill=COLORS[i])
        draw.text((x + 25, y - 2), label, font=font[16], fill="#172736")
    sheet.save(path, quality=91)


def run(args):
    if args.output.exists() or not args.output.resolve().is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Scegliere una cartella nuova in outputs/.")
    config = load_json(BASELINE)
    manifest = args.data_root / "manifest.csv"
    receipt = args.data_root / "receipt.json"
    data_hashes = {"manifest": sha256(manifest), "receipt": sha256(receipt)}
    day4 = load_json(ROOT / "Documenti/evidenze/emilio/giorno-04-verifica-sviluppo.json")["archive"]
    if data_hashes != {k: day4[f"{k}_sha256"] for k in data_hashes}:
        raise ValueError("Il pacchetto non corrisponde allo sviluppo congelato.")
    hashes = load_json(receipt)
    dataset = PilotDataset(manifest, split="val", size=config["size"],
                           mean=config["mean"], std=config["std"])
    ids = {r["sample_id"] for r in dataset.rows}
    if len(ids) != config["development_counts"]["val"]:
        raise ValueError("Conteggio di validation non corrispondente.")
    runs = [load_run(root, method, ids, data_hashes) for root, method in
            ((args.a_run, "A_RAW"), (args.b_run, "B_ENHANCED"))]
    replay = load_json(args.b_replay / "report.json")
    replay_dir = relative_file(args.b_replay, Path(replay["predictions_directory"]).name)
    index = read_index(replay_dir / "index.csv")
    if (set(index) != ids or replay["status"] != "PASSED" or replay["method"] != "B_ENHANCED"
            or replay["optimizer_updates_this_invocation"] != 0
            or replay["network_training_budget_consumed"] != 0
            or replay["checkpoint_sha256"] != runs[1]["report"]["checkpoint_sha256"]
            or replay["validation_export"]["threshold"] != runs[1]["threshold"]):
        raise ValueError("La nuova inferenza di B non corrisponde al checkpoint ricevuto.")
    frames = []
    for i, row in enumerate(dataset.rows):
        sid = row["sample_id"]
        for field in ("path", "mask_path", "valid_path", "bio_path", "robot_path", "conflict_path"):
            verified_file(dataset.root, row[field], hashes)
        sample = dataset[i]
        _, images = read_sample(dataset.root, row)
        target, valid, bio, robot = (np.asarray(images[k], dtype=bool) for k in ("target", "valid", "bio", "robot"))
        b_run = runs[1]
        mask_path = b_run["geometry"][sid]["mask_path"]
        if (sha256(relative_file(replay_dir, index[sid])) != b_run["receipt"][b_run["index"][sid]]
                or sha256(relative_file(replay_dir, mask_path)) != b_run["receipt"][mask_path]):
            raise ValueError(f"Nuova inferenza B diversa per {sid}.")
        a, b = [prediction(r, sample, sid, dataset.size) for r in runs]
        frame = {k: row[k] for k in ("sample_id", "camera", "group_id")}
        frame["valid_pixels"] = int(valid.sum())
        for name, run_data, pred in zip(("a", "b"), runs, (a, b)):
            counts = binary_counts(pred, target, valid)
            if any(run_data["images"][sid][k] != v for k, v in counts.items()):
                raise ValueError(f"Conteggi della consegna diversi per {name} {sid}.")
            frame.update({f"{name}_{k}": v for k, v in counts.items()})
            frame[f"{name}_predicted_debris_full_frame"] = int(pred.sum())
        for label, group in (("bio", bio), ("robot", robot), ("debris", target)):
            support = group & valid
            frame[f"{label}_support"] = int(support.sum())
            frame.update({f"{label}_{k}": v for k, v in transitions(a, b, support).items()})
        frames.append(frame)
    aggregate = {}
    for label in ("bio", "robot", "debris"):
        aggregate[label] = {k: sum(r[f"{label}_{k}"] for r in frames) for k in ("support", *STATE_KEYS)}
        group = aggregate[label]
        if group["support"] != sum(group[k] for k in STATE_KEYS):
            raise ValueError(f"Partizione incompleta per {label}.")
    totals = [scores({k: sum(r[f"{method}_{k}"] for r in frames) for k in COUNT_FIELDS})
              for method in ("a", "b")]
    for i, key in enumerate(("a_only", "b_only")):
        reference = runs[i]["metrics"]
        if totals[i] != reference["global"] or any(
                (aggregate[g]["support"], aggregate[g]["both"] + aggregate[g][key])
                != (reference["negative_groups"][g]["denominator"], reference["negative_groups"][g]["fp"])
                for g in ("bio", "robot")):
            raise ValueError("Le transizioni non ricostruiscono le metriche della consegna.")
    cases = select_cases(frames)
    args.output.mkdir(parents=True)
    save_table(args.output / "errori-per-immagine.csv", frames)
    gallery(args.output / "galleria-slano.jpg", dataset, runs, cases)
    summary = {"status": "PASSED", "images": len(frames), "site": "Slano", "data_sha256": data_hashes,
               "thresholds": {r["report"]["method"]: r["threshold"] for r in runs},
               "same_validation_geometry": True, "identical_npy_on_replay": len(ids),
               "identical_png_on_replay": len(ids), "paired_transitions": aggregate,
               "totals": dict(zip(("A_RAW", "B_ENHANCED"), totals)), "gallery_cases": cases,
               "checkpoints": {r["report"]["method"]: r["report"]["checkpoint_sha256"] for r in runs},
               "script_sha256": sha256(Path(__file__)), "optimizer_updates": 0}
    save_json(args.output / "rapporto.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data-root", "a-run", "b-run", "b-replay", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    run(parser.parse_args())
