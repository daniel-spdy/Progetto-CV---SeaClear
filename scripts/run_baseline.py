"""Controlla il pacchetto ed esegue A RAW o B Enhanced su richiesta esplicita.

Senza --train o --predict-from esegue soltanto il controllo dei dati. Le prove
sintetiche richiedono un marcatore coerente in tutti i campioni. La corsa reale
richiede il riferimento scritto ai controlli del giorno 4, senza imporre a Emilio
un nuovo formato di consegna.
"""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch
from torch.utils.data import DataLoader

from seaclear.baseline import config_checksum_matches, preflight, select_threshold, sha256, train_raw
from seaclear.data import PilotDataset
from seaclear.model import MobileNetUNet
from seaclear.predict import export_probabilities
from seaclear.train import seed_everything


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/baseline_ab_cpu.json"))
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--method", choices=("A_RAW", "B_ENHANCED", "C_SHARED"), default="A_RAW")
    parser.add_argument("--shared-config", type=Path)
    parser.add_argument("--recipe", type=Path)
    parser.add_argument("--recipe-evidence", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--train", action="store_true")
    mode.add_argument("--predict-from", type=Path)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--stop-after-epoch", type=int)
    parser.add_argument("--readiness-evidence", type=Path,
                        help="Nota gia condivisa che attesta maschere, quasi duplicati e overlay del giorno 4.")
    args = parser.parse_args()
    config = json.loads((ROOT / args.config).read_text(encoding="utf-8"))
    if config["device"] != "cpu" or config["optimizer"] != "Adam" or config["num_workers"] != 0:
        raise ValueError("Il percorso verificato usa CPU, Adam e num_workers=0.")
    if config["scheduler"] is not None or config["early_stopping"] or config["augmentation"] != "none_for_both_methods":
        raise ValueError("Scheduler, early stopping o augmentation non implementati in questo incremento.")
    if config["model"] != "unet_mobilenet_v3_small" or not config["freeze_encoder"] or not config["freeze_encoder_batchnorm"]:
        raise ValueError("Architettura o congelamento diversi dal candidato verificato.")
    if (config["checkpoint_selection"]["metric"] != "aggregated_debris_iou"
            or config["checkpoint_selection"]["threshold"] != 0.5
            or config["checkpoint_selection"]["tie_break"] != "earliest_epoch"
            or config["threshold_selection"]["tie_break"] != "closest_to_0.5_then_lower"):
        raise ValueError("Regola di selezione diversa da quella implementata.")
    synthetic = bool(config.get("synthetic_fixture", False))
    recipe = None
    recipe_sources = []
    enhanced_provenance = None
    shared = args.method == "C_SHARED"
    shared_spec = None
    if args.shared_config and not shared:
        raise ValueError("La configurazione delle viste alternate richiede C_SHARED.")
    if args.method in {"B_ENHANCED", "C_SHARED"}:
        from seaclear.enhancement import EnhancedDataset, load_recipe
        recipe_path = ROOT / (args.recipe or Path("configs/enhancement_wb_clahe.json"))
        frozen_path = ROOT / (args.recipe_evidence or Path("Documenti/evidenze/daniel/giorno-06-enhancement.json"))
        frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
        recipe = load_recipe(recipe_path)
        if (frozen["status"] != "PASSED" or not frozen["recipe_frozen_before_B"]
                or not frozen["visual_review"]["completed"] or recipe != frozen["recipe"]
                or not config_checksum_matches(recipe_path, frozen["recipe_sha256"])):
            raise ValueError("La ricetta Enhanced non coincide con quella congelata e verificata.")
        code_hash = frozen["automated_report"]["source_sha256"]["src/seaclear/enhancement.py"]
        if not config_checksum_matches(ROOT / "src/seaclear/enhancement.py", code_hash):
            raise ValueError("Codice Enhanced diverso da quello verificato al giorno 6.")
        recipe_sources = [recipe_path, frozen_path, ROOT / "requirements-enhancement.txt"]
        enhanced_provenance = {"recipe_path": str(recipe_path), "recipe_file_sha256": sha256(recipe_path),
                               "frozen_reference_sha256": frozen["recipe_sha256"],
                               "evidence_path": str(frozen_path), "evidence_file_sha256": sha256(frozen_path)}
        if shared:
            from seaclear.shared_views import AlternatingViewLoader, PairedValidationDataset, VIEWS, export_shared, validate_shared
            shared_path = ROOT / (args.shared_config or Path("configs/shared_views_cpu.json"))
            shared_spec = json.loads(shared_path.read_text(encoding="utf-8"))
            if (shared_spec["training"] != "alternate_successful_updates_raw_first"
                    or shared_spec["checkpoint_selection_view"] != "C_MEAN" or shared_spec["checkpoint_threshold"] != .5
                    or shared_spec["fusion"] != "float32_probability_mean_at_model_resolution_before_reprojection"
                    or shared_spec["views"] != list(VIEWS) or shared_spec["learned_gate"] is not False
                    or shared_spec["threshold_selection"] != "same_frozen_grid_independently_for_each_view_after_shared_checkpoint_selection"):
                raise ValueError("Specifiche C diverse dal percorso implementato e verificato.")
            recipe_sources.append(shared_path)
    elif args.recipe or args.recipe_evidence:
        raise ValueError("Specificare --method B_ENHANCED per usare una ricetta.")
    if not synthetic:
        review = json.loads((ROOT / config["day3_review"]).read_text(encoding="utf-8"))
        if review["status"] != "PASSED" or not config_checksum_matches(ROOT / args.config, review["fixed_config_sha256"]):
            raise ValueError("La configurazione reale non coincide con quella fissata al giorno 3.")
    if args.resume and not args.train:
        raise ValueError("La ripresa richiede --train.")
    if args.stop_after_epoch is not None and not args.train:
        raise ValueError("Il limite di epoca richiede --train.")
    root = (ROOT / args.data_root).resolve()
    checked = preflight(root, config, ROOT)
    receipt = json.loads((ROOT / config["initialization_receipt"]).read_text(encoding="utf-8"))
    initialization = (ROOT / config["initialization_checkpoint"]).resolve()
    if sha256(initialization) != receipt["checkpoint_sha256"]:
        raise ValueError("Inizializzazione A/B diversa dalla ricevuta.")
    if not synthetic and receipt["checkpoint_sha256"] != review["decision"]["initialization_sha256"]:
        raise ValueError("Inizializzazione diversa da quella fissata al giorno 3.")
    batches = math.ceil(checked["counts"]["train"] / config["batch_size"])
    if config["expected_updates_per_epoch"] != batches or config["maximum_updates_per_run"] != batches * config["epochs"]:
        raise ValueError("Budget non coerente con batch, conteggi ed epoche.")
    if not args.train and not args.predict_from:
        print(json.dumps({**checked, "initialization_verified": True, "method": args.method,
                          "enhancement_recipe_verified": recipe is not None, "optimizer_updates": 0}, indent=2))
        return
    readiness = None
    if args.train and not synthetic:
        if args.readiness_evidence is None:
            raise ValueError("Per A/B serve il riferimento ai controlli reali del giorno 4; il preflight non attesta i quasi duplicati.")
        evidence = (ROOT / args.readiness_evidence).resolve()
        if not evidence.is_file() or evidence.stat().st_size == 0:
            raise ValueError("Evidenza del giorno 4 assente o vuota.")
        readiness = {"path": str(evidence), "sha256": sha256(evidence),
                     "scope": "Riferimento fornito dall'operatore; contenuto da riesaminare, non certificato dal software."}
    if args.output is None:
        raise ValueError("Specificare una cartella --output.")
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("La corsa deve scrivere dentro outputs/.")
    if args.resume:
        resume = (ROOT / args.resume).resolve()
        if not output.exists() or resume != output / "checkpoint_last.pt":
            raise ValueError("Riprendere solo checkpoint_last.pt nella stessa cartella della corsa.")
    elif output.exists():
        raise FileExistsError("Output esistente: scegliere una cartella nuova o riprendere la stessa corsa.")
    effective = dict(config, package_manifest_sha256=checked["manifest_sha256"],
                     package_receipt_sha256=checked["receipt_sha256"],
                     initialization_sha256=receipt["checkpoint_sha256"], method=args.method)
    comparison = None
    if recipe is not None:
        effective.update(enhancement_recipe=recipe, enhancement_recipe_reference_sha256=frozen["recipe_sha256"])
        if shared:
            effective["shared_views"] = shared_spec
        if not synthetic:
            reference_path = ROOT / "Documenti/evidenze/daniel/giorno-05-A-finale.json"
            reference = json.loads(reference_path.read_text(encoding="utf-8"))["run_report"]
            common = {k: v for k, v in effective.items()
                      if k not in {"enhancement_recipe", "enhancement_recipe_reference_sha256", "shared_views"}}
            common["method"] = "A_RAW"
            if reference["status"] != "PASSED" or reference["training"]["completed_epochs"] != 20 or common != reference["config"]:
                raise ValueError("Dati, inizializzazione, loss o budget di B diversi dalla A completata.")
            comparison = {"reference": reference_path.relative_to(ROOT).as_posix(),
                          "reference_sha256": sha256(reference_path), "common_config_matches_A": True}
            recipe_sources.append(reference_path)
    if not args.resume:
        output.mkdir(parents=True)
    seed_everything(config["seed"], config["torch_threads"])
    model = MobileNetUNet(weights=None, freeze_encoder=True)
    initial = torch.load(initialization, map_location="cpu", weights_only=True)
    model.load_state_dict(initial["model_state"])
    if args.resume:
        progress = torch.load(resume, map_location="cpu", weights_only=True)
        if progress["config"] != effective or progress["manifest_sha256"] != checked["manifest_sha256"]:
            raise ValueError("Dati, inizializzazione o configurazione cambiati: non riprendere.")
    datasets = {s: PilotDataset(root / "manifest.csv", split=s, size=config["size"],
                               mean=config["mean"], std=config["std"]) for s in ("train", "val")}
    if shared:
        validation_dataset = PairedValidationDataset(datasets["val"], recipe)
    elif recipe is not None:
        # Stessa vista in training, validation, ricerca della soglia e inferenza.
        datasets = {s: EnhancedDataset(ds, recipe) for s, ds in datasets.items()}
    generator = torch.Generator().manual_seed(config["seed"])
    train_loader = DataLoader(datasets["train"], batch_size=config["batch_size"], shuffle=True,
                              generator=generator, num_workers=0)
    if shared:
        train_loader = AlternatingViewLoader(train_loader, recipe, updates=progress["updates"] if args.resume else 0)
    val_loader = DataLoader(validation_dataset if shared else datasets["val"],
                            batch_size=config["batch_size"], shuffle=False, num_workers=0)
    sources = list((ROOT / "src/seaclear").glob("*.py")) + [Path(__file__).resolve(), ROOT / args.config] + recipe_sources
    hashes = {}
    for source in sources:
        relative = source.relative_to(ROOT)
        destination = output / "code" / relative
        if args.resume and destination.exists() and sha256(destination) != sha256(source):
            raise ValueError("Codice cambiato dalla corsa salvata: verificare la modifica prima della ripresa.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        hashes[relative.as_posix()] = sha256(source)
    report = {"status": "STARTED", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "run_id": output.name, "responsible": "Daniel Spedicato", "synthetic": synthetic,
              "commit_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_sha256": hashes, "config": effective, "preflight": checked,
              "readiness_evidence": readiness, "device": "cpu", "method": args.method,
              "versions": {p: version(p) for p in ("torch", "torchvision", "numpy", "Pillow", "pycocotools")},
              "optimizer_updates_this_invocation": 0, "network_training_budget_consumed": 0,
              "resume": bool(args.resume), "prediction_only": bool(args.predict_from)}
    if recipe is not None:
        report["enhancement"] = enhanced_provenance
        report["comparison_with_A"] = comparison
        report["versions"]["opencv-python-headless"] = version("opencv-python-headless")
    # Configurazione e istruzioni effettive sono conservate anche prima del primo passo.
    (output / "effective_config.json").write_text(json.dumps(effective, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / ("launch-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")).write_text(
        json.dumps({"argv": sys.argv, "python": sys.version, "executable": sys.executable,
                    "working_directory": str(ROOT), "commit_base": report["commit_base"],
                    "working_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True))},
                   indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    invocation = output / ("invocation-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    begin = perf_counter()
    try:
        if args.train:
            extra = {"validation_fn": validate_shared} if shared else {}
            result = train_raw(model, train_loader, val_loader, effective, output,
                               checked["manifest_sha256"], generator,
                               resume=resume if args.resume else None, stop_after_epoch=args.stop_after_epoch, **extra)
            report["training"] = result
            report["optimizer_updates_this_invocation"] = result["updates_this_invocation"]
            report["network_training_budget_consumed"] = int(not synthetic and not args.resume and result["updates"] > 0)
            checkpoint = output / "checkpoint_best.pt"
            if shared and not result["partial"]:
                grid = json.loads((output / "thresholds.json").read_text(encoding="utf-8"))
                thresholds = {view: select_threshold([r["views"][view] for r in grid])["threshold"] for view in VIEWS}
                final = torch.load(checkpoint, map_location="cpu", weights_only=True)
                final["selected_thresholds"] = thresholds
                from seaclear.baseline import atomic_save
                atomic_save(final, checkpoint)
                (output / "thresholds-by-view.json").write_text(json.dumps(thresholds, indent=2) + "\n", encoding="utf-8")
        else:
            checkpoint = (ROOT / args.predict_from).resolve()
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if state.get("kind") != "baseline_best" or state["config"] != effective:
            raise ValueError("Checkpoint migliore estraneo ai dati o alla configurazione.")
        model.load_state_dict(state["model_state"])
        report["checkpoint_sha256"] = sha256(checkpoint)
        threshold = state["selected_threshold"] if state["selected_threshold"] is not None else 0.5
        # Ogni invocazione ha una destinazione distinta: la ripresa non sovrascrive predizioni precedenti.
        predictions = output / ("predictions-" + invocation.stem)
        predictions.mkdir()
        report["predictions_directory"] = predictions.relative_to(ROOT).as_posix()
        if shared:
            thresholds = state.get("selected_thresholds", {view: .5 for view in VIEWS})
            if state["selected_threshold"] is not None and "selected_thresholds" not in state:
                raise ValueError("Checkpoint C finale privo delle tre soglie.")
            report["validation_export"] = export_shared(model, val_loader, predictions, config["size"], thresholds)
            report["selected_thresholds"] = thresholds
            for view in VIEWS:
                report["validation_export"]["views"][view]["index"] = (predictions / view / "index.csv").relative_to(ROOT).as_posix()
        else:
            report["validation_export"] = export_probabilities(model, val_loader, predictions, config["size"], threshold)
        report["status"] = "PASSED"
    except Exception:
        report["status"] = "FAILED"
        report["error"] = traceback.format_exc()
        # Anche un'epoca interrotta lascia i log dei passi gia eseguiti.
        records = [json.loads(line) for p in output.glob("batches-*.jsonl")
                   for line in p.read_text(encoding="utf-8").splitlines() if line]
        if any("update" in r for r in records):
            report["updates_recorded_in_logs"] = max(r.get("update", 0) for r in records)
            report["network_training_budget_consumed"] = int(not synthetic and not args.resume and args.train)
        raise
    finally:
        report["seconds_this_invocation"] = perf_counter() - begin
        payload = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        invocation.write_text(payload, encoding="utf-8")
        (output / "report.json").write_text(payload, encoding="utf-8")
        print(json.dumps({k: report[k] for k in ("status", "synthetic", "optimizer_updates_this_invocation",
                                                "network_training_budget_consumed")}, indent=2))


if __name__ == "__main__":
    main()
