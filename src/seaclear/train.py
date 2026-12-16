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


def save_checkpoint(path, model, optimizer, config, manifest_sha256, updates, epoch, generator,
                    *, history=None, extra=None):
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
    if next(model.parameters()).is_cuda:
        payload["cuda_rng_states"] = torch.cuda.get_rng_state_all()
    if history is not None:
        payload["training_history"] = history
    if extra:
        if payload.keys() & extra.keys():
            raise ValueError("I metadati aggiuntivi non possono sostituire lo stato della corsa.")
        payload.update(extra)
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    torch.save(payload, temporary)
    temporary.replace(path)


def restore_checkpoint(path, model, optimizer, config, manifest_sha256, generator):
    """Ripristina una corsa a fine epoca, controllando identità di dati e config.

    Un salvataggio intermedio non contiene il cursore del sampler: rifiutarlo
    evita di ripetere silenziosamente batch già utilizzati. In caso di interruzione
    durante un'epoca si riparte dall'ultima epoca completata e salvata.
    """
    state = torch.load(path, map_location="cpu", weights_only=True)
    if state["config"] != config or state["manifest_sha256"] != manifest_sha256:
        raise ValueError("Config o manifest diversi: non e la stessa corsa.")
    if state["completed_epochs"] < 1:
        raise ValueError("Ripresa ammessa solo da un'epoca completata.")
    if next(model.parameters()).is_cuda and "cuda_rng_states" not in state:
        raise ValueError("Il checkpoint non contiene lo stato casuale CUDA.")
    model.load_state_dict(state["model_state"])
    optimizer.load_state_dict(state["optimizer_state"])
    random.setstate(state["python_rng_state"])
    numpy_state = state["numpy_rng_state"]
    np.random.set_state((numpy_state[0], np.asarray(numpy_state[1], dtype=np.uint32),
                         numpy_state[2], numpy_state[3], numpy_state[4]))
    torch.set_rng_state(state["torch_rng_state"])
    generator.set_state(state["loader_generator_state"])
    if "cuda_rng_states" in state and next(model.parameters()).is_cuda:
        torch.cuda.set_rng_state_all(state["cuda_rng_states"])
    return state


def train_epochs(model, loader, config, output, manifest_sha256, generator,
                 *, resume=None, stop_after_epoch=None):
    """Ciclo CPU riprendibile con checkpoint atomico a ogni epoca completata.

    Il limite stop_after_epoch interrompe la prova senza cambiare la config
    della corsa. La selezione del checkpoint su validation verra collegata
    al ciclo delle baseline quando sara disponibile il pacchetto di sviluppo.
    """
    if config["device"] != "cpu" or config["optimizer"] != "Adam":
        raise ValueError("Questo ciclo verificato richiede CPU e Adam.")
    optimizer = torch.optim.Adam((p for p in model.parameters() if p.requires_grad),
                                 lr=config["learning_rate"])
    output = Path(output)
    checkpoint = output / "checkpoint_last.pt"
    updates, completed, history = 0, 0, []
    if resume:
        state = restore_checkpoint(resume, model, optimizer, config, manifest_sha256, generator)
        updates, completed = state["updates"], state["completed_epochs"]
        history = state.get("training_history", [])
    elif checkpoint.exists():
        raise FileExistsError("Checkpoint gia presente: indicare la ripresa della stessa corsa.")
    end = config["epochs"] if stop_after_epoch is None else stop_after_epoch
    if not completed < end <= config["epochs"]:
        raise ValueError("La ripresa deve proseguire entro le epoche della configurazione.")
    for epoch in range(completed, end):
        model.train()
        epoch_log = []
        for batch in loader:
            if not batch["valid"].any():
                epoch_log.append({"sample_ids": list(batch["sample_id"]), "skipped": True})
                continue
            optimizer.zero_grad(set_to_none=True)
            loss = segmentation_loss(model(batch["image"]), batch["target"], batch["valid"],
                                     dice_weight=config["dice_weight"], smooth=config["dice_smooth"])
            if not torch.isfinite(loss["total"]):
                raise ValueError("Loss non finita: ripartire dall'ultima epoca completata.")
            loss["total"].backward()
            if not all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters()):
                raise ValueError("Gradiente non finito: aggiornamento non eseguito.")
            optimizer.step()
            updates += 1
            epoch_log.append({"update": updates, "sample_ids": list(batch["sample_id"]),
                              "loss": {k: v.item() for k, v in loss.items()}})
        history.append({"epoch": epoch + 1, "batches": epoch_log})
        # La cronologia nel checkpoint e la fonte autorevole dopo un'interruzione.
        save_checkpoint(checkpoint, model, optimizer, config, manifest_sha256,
                        updates, epoch + 1, generator, history=history)
        (output / "epochs.json").write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    return {"updates": updates, "completed_epochs": end, "checkpoint": str(checkpoint)}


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
