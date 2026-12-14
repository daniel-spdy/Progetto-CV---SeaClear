"""Esegue il pilota tecnico e conserva checkpoint, stato casuale e log.

Questo ciclo serve alla consegna del giorno 2: non seleziona iperparametri su
Slano e non sostituisce la configurazione definitiva delle corse RAW/Enhanced.
"""

import json
from pathlib import Path
import random
from time import perf_counter

import numpy as np
import torch

from .model import segmentation_loss


def seed_everything(seed, threads):
    """Fissa gli stati casuali e il determinismo del profilo CPU del pilota."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(threads)
    torch.use_deterministic_algorithms(True)


def save_checkpoint(path, model, optimizer, config, manifest_sha256, updates, epoch, generator):
    """Salva pesi e stati necessari alla futura ripresa, con sostituzione atomica.

    Lo stato NumPy viene convertito in liste e tipi Python per poter caricare
    il checkpoint con weights_only=True, senza classi personalizzate.
    """
    numpy_state = np.random.get_state()
    payload = {
        "format_version": 1, "model_state": model.state_dict(),
        "optimizer_state": optimizer.state_dict(), "config": config,
        "manifest_sha256": manifest_sha256, "updates": updates,
        "completed_epochs": epoch, "python_rng_state": random.getstate(),
        "numpy_rng_state": (numpy_state[0], numpy_state[1].tolist(),
                            int(numpy_state[2]), int(numpy_state[3]), float(numpy_state[4])),
        "torch_rng_state": torch.get_rng_state(),
        "loader_generator_state": generator.get_state(),
    }
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    torch.save(payload, temporary)
    temporary.replace(path)


def train_pilot(model, loader, config, output, manifest_sha256, generator):
    """Esegue al massimo il numero autorizzato di aggiornamenti su Bistrina."""
    if config["device"] != "cpu" or config["optimizer"] != "Adam":
        raise ValueError("Il pilota locale richiede CPU e ottimizzatore Adam.")
    optimizer = torch.optim.Adam((p for p in model.parameters() if p.requires_grad),
                                 lr=config["learning_rate"])
    checkpoint = Path(output) / "checkpoint_last.pt"
    history, skipped, updates = [], [], 0
    # Il primo salvataggio verifica la serializzazione prima di modificare i pesi.
    save_checkpoint(checkpoint, model, optimizer, config, manifest_sha256, 0, 0, generator)
    torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.train()
    start = perf_counter()
    with (Path(output) / "training.jsonl").open("w", encoding="utf-8") as log:
        for epoch in range(config["epochs"]):
            for batch in loader:
                if updates >= config["max_updates"]:
                    break
                if not batch["valid"].any():
                    skipped.append(list(batch["sample_id"]))
                    log.write(json.dumps({"skipped_no_valid_pixels": batch["sample_id"]}) + "\n")
                    log.flush()
                    continue
                optimizer.zero_grad(set_to_none=True)
                begin = perf_counter()
                logits = model(batch["image"])
                loss = segmentation_loss(logits, batch["target"], batch["valid"],
                                         dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
                if not torch.isfinite(loss["total"]):
                    raise ValueError("Loss non finita: interrompere la stessa corsa e conservare il checkpoint.")
                loss["total"].backward()
                if not all(p.grad is None or torch.isfinite(p.grad).all()
                           for p in model.parameters()):
                    raise ValueError("Gradiente non finito: aggiornamento non eseguito.")
                optimizer.step()
                updates += 1
                record = {"update": updates, "epoch": epoch + 1,
                          "sample_ids": list(batch["sample_id"]),
                          "valid_pixels": batch["valid"].sum().item(),
                          "loss": {name: value.item() for name, value in loss.items()},
                          "forward_loss_backward_step_seconds": perf_counter() - begin}
                begin = perf_counter()
                # Anche a metà pilota restano disponibili l'ultimo stato e il log.
                save_checkpoint(checkpoint, model, optimizer, config, manifest_sha256,
                                updates, 0, generator)
                record["checkpoint_seconds"] = perf_counter() - begin
                log.write(json.dumps(record) + "\n")
                log.flush()
                history.append(record)
            if updates >= config["max_updates"]:
                break
    # Una sola epoca è prevista: si distingue il completamento dal salvataggio intermedio.
    completed = 1 if len(history) + len(skipped) == len(loader) else 0
    save_checkpoint(checkpoint, model, optimizer, config, manifest_sha256,
                    updates, completed, generator)
    return {"updates": updates, "completed_epochs": completed,
            "skipped_batches": skipped, "batches": history,
            "training_and_checkpoint_seconds": perf_counter() - start,
            "checkpoint": str(checkpoint)}
