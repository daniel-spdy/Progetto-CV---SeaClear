"""Controlli e ciclo CPU di A RAW, condivisi dalla prova sintetica e dalla baseline.

Il modulo usa il lettore e le metriche di Emilio senza modificarne i formati.
Il checkpoint ultimo e la fonte autorevole anche per ricostruire il migliore
se una sessione si interrompe durante la scrittura dei file derivati.
"""

import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter
import uuid

import numpy as np
from PIL import Image
import torch

from .data import PilotDataset, read_sample, relative_file
from .evaluate import binary_counts, original_probability, scores
from .model import segmentation_loss
from .train import restore_checkpoint, save_checkpoint


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def config_checksum_matches(path, expected):
    """Accetta solo la conversione LF/CRLF del JSON fissato, senza ignorare altri byte."""
    raw = Path(path).read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    return expected in {hashlib.sha256(data).hexdigest() for data in (raw, lf, lf.replace(b"\n", b"\r\n"))}


def preflight(root, config, project_root):
    """Verifica il pacchetto di sviluppo senza generare o correggere dati.

    Il manifest di trasporto puo avere percorsi diversi dal CSV congelato;
    ID, sito, camera, gruppo e policy devono invece coincidere. La ricevuta
    gia adottata nel pilota deve coprire manifest, immagini e maschere.
    """
    root = Path(root).resolve()
    canonical = Path(project_root) / config["development_manifest"]
    if sha256(canonical) != config["development_manifest_sha256"]:
        raise ValueError("Hash del manifest congelato non corrispondente.")
    with canonical.open(encoding="utf-8-sig", newline="") as stream:
        expected = list(csv.DictReader(stream))
    manifest = root / "manifest.csv"
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    ids = {r["sample_id"] for r in rows}
    if len(ids) != len(rows) or ids != {r["sample_id"] for r in expected}:
        raise ValueError("ID mancanti, duplicati o diversi dal campione congelato.")
    expected_by_id = {r["sample_id"]: r for r in expected}
    identity = ("source_image_id", "site", "split", "camera", "group_id", "validity_policy")
    synthetic = bool(config.get("synthetic_fixture", False))
    for row in rows:
        if (row["site"], row["split"]) not in {("Bistrina", "train"), ("Slano", "val")}:
            raise ValueError("Il pacchetto di sviluppo contiene siti o split estranei.")
        if any(row[k] != expected_by_id[row["sample_id"]][k] for k in identity):
            raise ValueError("Metadati del trasporto diversi dal manifest congelato.")
        if row["validity_policy"] != config["validity_policy"]:
            raise ValueError("Policy dei pixel validi incoerente.")
        marker = row.get("dataset_version") == "synthetic-baseline-v1" and row.get("source_url") == "synthetic://fixture"
        if marker != synthetic:
            raise ValueError("La modalita sintetica non corrisponde alla provenienza dei campioni.")
    counts = {split: sum(r["split"] == split for r in rows) for split in ("train", "val")}
    if counts != config["development_counts"]:
        raise ValueError("Conteggi diversi dalla configurazione.")
    receipt = json.loads((root / "receipt.json").read_text(encoding="utf-8"))
    if not isinstance(receipt, dict) or receipt.get("manifest.csv") != sha256(manifest):
        raise ValueError("Ricevuta assente o priva del manifest verificato.")
    for name, digest in receipt.items():
        if sha256(relative_file(root, name)) != digest:
            raise ValueError("File diverso dalla ricevuta: " + name)
    support = {s: 0 for s in counts}
    for row in rows:
        for field in ("path", "mask_path", "valid_path", "bio_path", "robot_path", "conflict_path"):
            relative_file(root, row[field])
            if row[field] not in receipt:
                raise ValueError("File non coperto dalla ricevuta: " + row[field])
        rgb, images = read_sample(root, row)
        masks = {k: np.asarray(v).astype(bool) for k, v in images.items()}
        negative = masks["bio"] | masks["robot"]
        conflict = masks["target"] & negative
        valid = (masks["target"] | negative) & ~conflict
        if not np.array_equal(valid, masks["valid"]):
            raise ValueError("Validita incoerente con la policy.")
        with Image.open(relative_file(root, row["conflict_path"])) as image:
            if image.mode != "L" or image.size != rgb.size or not np.isin(np.asarray(image), (0, 1)).all():
                raise ValueError("Maschera conflict non valida.")
            if not np.array_equal(np.asarray(image).astype(bool), conflict):
                raise ValueError("Maschera conflict incoerente.")
        support[row["split"]] += int(valid.sum())
    if not all(support.values()):
        raise ValueError("Uno split non contiene pixel validi.")
    if not synthetic:
        # Si controlla il JSON filtrato, senza consultare il COCO originale completo.
        source_ids = {int(r["source_image_id"]) for r in rows}
        labels = {r.get("label_path", "") for r in rows}
        if not all(labels):
            raise ValueError("Manca il riferimento alle annotazioni filtrate.")
        for name in labels:
            if name not in receipt:
                raise ValueError("Annotazioni non coperte dalla ricevuta.")
            annotations = json.loads(relative_file(root, name).read_text(encoding="utf-8"))
            if {im["id"] for im in annotations["images"]} != source_ids or any(
                    a["image_id"] not in source_ids for a in annotations["annotations"]):
                raise ValueError("JSON non filtrato ai soli campioni di sviluppo.")
    # Il lettore condiviso controlla anche tipi, resize e validita del padding.
    resized_support = {s: 0 for s in counts}
    for split in counts:
        for sample in PilotDataset(manifest, split=split, size=config["size"], mean=config["mean"], std=config["std"]):
            if sample["image"].dtype != np.float32 or not np.isfinite(sample["image"]).all():
                raise ValueError("Immagine normalizzata non valida.")
            resized_support[split] += int(sample["valid"].sum())
    if not all(resized_support.values()):
        raise ValueError("Uno split non conserva pixel validi dopo il resize.")
    return {"status": "PASSED", "counts": counts, "valid_pixels": support,
            "resized_valid_pixels": resized_support,
            "manifest_sha256": sha256(manifest), "receipt_sha256": sha256(root / "receipt.json"),
            "receipt_files_verified": len(receipt), "synthetic": synthetic}


def validate_original(model, loader, size, thresholds):
    """Aggrega le metriche nella geometria originale, riproiettando prima della soglia."""
    totals = {float(t): {k: 0 for k in ("tp", "fp", "fn", "tn")} for t in thresholds}
    by_id = {r["sample_id"]: r for r in loader.dataset.rows}
    model.eval()
    with torch.inference_mode():
        for batch in loader:
            probability = model(batch["image"]).softmax(1)[:, 1].cpu().numpy()
            for index, sid in enumerate(batch["sample_id"]):
                p = original_probability(probability[index], batch["original_hw"][index].tolist(),
                                         batch["resized_hw"][index].tolist(),
                                         batch["padding_ltrb"][index].tolist(), size)
                _, masks = read_sample(loader.dataset.root, by_id[sid])
                for threshold, total in totals.items():
                    counts = binary_counts(p, np.asarray(masks["target"]), np.asarray(masks["valid"]), threshold)
                    for key in total:
                        total[key] += counts[key]
    return [{"threshold": threshold, **scores(total)} for threshold, total in totals.items()]


def select_threshold(results):
    """Massima IoU; parita risolta con distanza da 0,5 e poi soglia inferiore."""
    defined = [r for r in results if r["iou"] is not None]
    if not defined:
        raise ValueError("IoU indefinita su tutta la griglia di soglie.")
    return min(defined, key=lambda r: (-r["iou"], round(abs(r["threshold"] - 0.5), 12), r["threshold"]))


def atomic_save(payload, path):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    torch.save(payload, temporary)
    temporary.replace(path)


def train_raw(model, train_loader, val_loader, config, output, manifest_sha256, generator,
              *, resume=None, stop_after_epoch=None, validation_fn=validate_original):
    """Esegue il ciclo A con ultima epoca atomica e migliore ricostruibile.

    Il migliore e incorporato nell'ultimo checkpoint: un crash tra le due
    scritture non perde la selezione. La cronologia nel checkpoint prevale
    sui log delle epoche interrotte, conservati separatamente per il costo.
    """
    output = Path(output)
    optimizer = torch.optim.Adam((p for p in model.parameters() if p.requires_grad),
                                 lr=config["learning_rate"], weight_decay=config["weight_decay"])
    checkpoint = output / "checkpoint_last.pt"
    history, updates, completed = [], 0, 0
    best = {"epoch": None, "iou": None, "model_state": None}
    if resume:
        state = restore_checkpoint(resume, model, optimizer, config, manifest_sha256, generator)
        if "baseline_state" not in state:
            raise ValueError("Checkpoint estraneo al ciclo baseline.")
        updates, completed, history = state["updates"], state["completed_epochs"], state["training_history"]
        best = state["baseline_state"]
    elif checkpoint.exists():
        raise FileExistsError("Corsa gia presente: specificare la ripresa.")
    end = config["epochs"] if stop_after_epoch is None else stop_after_epoch
    if not (0 <= completed <= end <= config["epochs"]) or (completed == end != config["epochs"]):
        raise ValueError("Intervallo di epoche non valido.")
    start_updates = updates
    log_path = output / ("batches-" + uuid.uuid4().hex[:8] + ".jsonl")
    with log_path.open("x", encoding="utf-8") as log:
        for epoch in range(completed, end):
            epoch_begin = perf_counter()
            model.train()
            epoch_log = []
            for batch in train_loader:
                if not batch["valid"].any():
                    record = {"sample_ids": list(batch["sample_id"]), "skipped_no_valid_pixels": True}
                    epoch_log.append(record)
                    log.write(json.dumps({"epoch": epoch + 1, **record}) + "\n")
                    log.flush()
                    continue
                if updates >= config["maximum_updates_per_run"]:
                    raise ValueError("Budget di aggiornamenti esaurito: non proseguire con dati o epoche diversi.")
                begin = perf_counter()
                optimizer.zero_grad(set_to_none=True)
                loss = segmentation_loss(model(batch["image"]), batch["target"], batch["valid"],
                                         dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
                if not torch.isfinite(loss["total"]):
                    raise ValueError("Loss non finita.")
                loss["total"].backward()
                if not all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters()):
                    raise ValueError("Gradiente non finito, passo Adam non eseguito.")
                optimizer.step()
                updates += 1
                record = {"update": updates, "sample_ids": list(batch["sample_id"]),
                          "loss": {k: v.item() for k, v in loss.items()}}
                if "training_view" in batch:
                    record["view"] = batch["training_view"]
                epoch_log.append(record)
                log.write(json.dumps({"epoch": epoch + 1, **record,
                                      "compute_seconds": perf_counter() - begin}) + "\n")
                log.flush()
            validation_begin = perf_counter()
            validation = validation_fn(model, val_loader, config["size"],
                                           [config["checkpoint_selection"]["threshold"]])[0]
            validation_seconds = perf_counter() - validation_begin
            if validation["iou"] is None:
                raise ValueError("IoU di validation indefinita: checkpoint non selezionabile.")
            if best["iou"] is None or validation["iou"] > best["iou"]:
                best = {"epoch": epoch + 1, "iou": validation["iou"],
                        "model_state": {k: v.detach().clone() for k, v in model.state_dict().items()}}
            history.append({"epoch": epoch + 1, "batches": epoch_log, "validation": validation})
            save_begin = perf_counter()
            save_checkpoint(checkpoint, model, optimizer, config, manifest_sha256,
                            updates, epoch + 1, generator, history=history,
                            extra={"baseline_state": best})
            materialize_best(best, config, manifest_sha256, output)
            (output / "epochs.json").write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
            log.write(json.dumps({"event": "epoch_completed", "epoch": epoch + 1,
                                  "validation_seconds": validation_seconds,
                                  "checkpoint_and_history_seconds": perf_counter() - save_begin,
                                  "epoch_seconds": perf_counter() - epoch_begin}) + "\n")
            log.flush()
    # La griglia viene valutata solo sul migliore, dopo aver esaurito le epoche previste.
    model.load_state_dict(best["model_state"])
    selected = None
    if end == config["epochs"]:
        grid = validation_fn(model, val_loader, config["size"], config["threshold_selection"]["grid"])
        selected = select_threshold(grid)
        (output / "thresholds.json").write_text(json.dumps(grid, indent=2) + "\n", encoding="utf-8")
    materialize_best(best, config, manifest_sha256, output, selected=selected)
    return {"completed_epochs": end, "updates": updates, "updates_this_invocation": updates - start_updates,
            "best_epoch": best["epoch"], "best_iou_at_0_5": best["iou"],
            "selected_threshold": selected["threshold"] if selected else None,
            "log": log_path.name, "partial": end < config["epochs"]}


def materialize_best(best, config, manifest_sha256, output, *, selected=None):
    """Scrive il file per inferenza dalla selezione custodita nell'ultimo checkpoint."""
    atomic_save({"kind": "baseline_best", "model_state": best["model_state"], "config": config,
                 "manifest_sha256": manifest_sha256, "selected_epoch": best["epoch"],
                 "iou_at_0_5": best["iou"], "selected_threshold": selected["threshold"] if selected else None},
                Path(output) / "checkpoint_best.pt")
