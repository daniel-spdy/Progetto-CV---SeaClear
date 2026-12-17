"""Ricontrolla le tabelle di Emilio e prepara il confronto finale di Daniel.

Usa soltanto CSV e rapporti già consegnati: non apre immagini, maschere o
checkpoint e non ripete la campagna di test. Non sostituisce il valutatore
dalle maschere, che resta responsabilità di Emilio.
"""

import csv
import hashlib
import json
import math
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "Documenti/evidenze"
SOURCE = EVIDENCE / "emilio/giorno-12-lokrum"
OUTPUT = EVIDENCE / "daniel/giorno-13"


def require(condition, message):
    """Interrompe il controllo prima di salvare un esito positivo non verificato."""
    if not condition:
        raise ValueError(message)


def digest(path, normalize=False):
    data = path.read_bytes()
    if normalize:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def close(actual, expected, label, tolerance=1e-12):
    require(math.isclose(float(actual), expected, rel_tol=0, abs_tol=tolerance), label)


def write_csv(path, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def main():
    source_verification = load_json(SOURCE / "verifica.json")
    checked_hashes = {}
    for name, expected in source_verification["artifact_sha256"].items():
        actual = digest(SOURCE / name, normalize=name.endswith((".csv", ".json")))
        require(actual == expected, f"Impronta diversa: {name}")
        checked_hashes[name] = actual

    protocol = load_json(ROOT / "configs/final_protocol.json")
    # Il blocco scientifico va controllato anche se questa analisi non esegue reti.
    for name, expected in protocol["source_sha256_LF"].items():
        require(digest(ROOT / name, normalize=True) == expected, f"Blocco modificato: {name}")

    global_rows = rows(SOURCE / "globali.csv")
    global_by_method = {row["method"]: row for row in global_rows}
    expected_methods = set(protocol["operative_methods"]) | {"ALL_DEBRIS"}
    require(len(global_rows) == 6 and set(global_by_method) == expected_methods, "Metodi incompleti")
    per_image = rows(SOURCE / "per-immagine.csv")
    require(len(per_image) == 600, "Numero di righe per immagine diverso da 600")
    count_columns = ("tp", "fp", "fn", "tn", "valid_pixels", "bio_fp", "robot_fp")
    ids_by_method = {}
    for method, row in global_by_method.items():
        selected = [item for item in per_image if item["method"] == method]
        ids = {item["sample_id"] for item in selected}
        require(len(selected) == len(ids) == 100, f"ID mancanti o duplicati: {method}")
        ids_by_method[method] = ids
        for column in count_columns:
            require(sum(int(item[column]) for item in selected) == int(row[column]), f"Somma {method}/{column}")
        tp, fp, fn, tn = (int(row[key]) for key in ("tp", "fp", "fn", "tn"))
        require(tp + fp + fn + tn == int(row["valid_pixels"]), f"Supporto {method}")
        for metric, value in {
            "iou": tp / (tp + fp + fn), "dice": 2 * tp / (2 * tp + fp + fn),
            "precision": tp / (tp + fp), "recall": tp / (tp + fn),
            "bio_fp_rate": int(row["bio_fp"]) / int(row["bio_valid"]),
            "robot_fp_rate": int(row["robot_fp"]) / int(row["robot_valid"]),
        }.items():
            close(row[metric], value, f"Metrica {method}/{metric}")
        for group in ("bio", "robot"):
            require(sum(int(item[f"{group}_support"]) for item in selected) == int(row[f"{group}_valid"]), f"Supporto {group}")
        if method != "ALL_DEBRIS":
            close(row["threshold"], protocol["operative_methods"][method]["threshold"], f"Soglia {method}")
    require(all(ids == ids_by_method["A_RAW"] for ids in ids_by_method.values()), "ID diversi fra metodi")

    domain_rows = rows(SOURCE / "domini.csv")
    require(len(domain_rows) == 30, "Numero di righe per dominio diverso da 30")
    for row in domain_rows:
        selected = [item for item in per_image if item["method"] == row["method"] and
                    (row["level"] != "telecamera" or item["camera"] == row["group_or_camera"])]
        require(len(selected) == int(row["images"]), "Conteggio immagini per dominio")
        for column in count_columns:
            require(sum(int(item[column]) for item in selected) == int(row[column]), f"Dominio {row['group_or_camera']}/{column}")

    slano = {row["method"]: row for row in rows(EVIDENCE / "emilio/giorno-10-slano-ABC.csv")}
    timing_path = EVIDENCE / "daniel/giorno-12-lokrum-integrita-e-tempi.json"
    timing = load_json(timing_path)
    require(timing["report_sha256"] == source_verification["prediction_archive"]["report_sha256"], "Rapporti di origine diversi")
    comparison = []
    for method, row in global_by_method.items():
        # C produce tutte le tre viste nella stessa esecuzione: il costo si
        # riporta una sola volta sulla media, senza inventare tempi delle viste.
        cost_key = "C_SHARED" if method == "C_MEAN" else method
        seconds = timing["seconds_per_model"].get(cost_key)
        if seconds is not None:
            close(seconds, source_verification["cpu_seconds_verified_from_official_report"][cost_key], "Tempi CPU")
        comparison.append({
            "method": method, "threshold": row["threshold"],
            "slano_iou": float(slano[method]["iou"]), "lokrum_iou": float(row["iou"]),
            "lokrum_delta_vs_A_pp": 100 * (float(row["iou"]) - float(global_by_method["A_RAW"]["iou"])),
            "lokrum_bio_fp_rate": float(row["bio_fp_rate"]),
            "lokrum_robot_fp_rate": float(row["robot_fp_rate"]),
            "cpu_seconds_100_images": seconds if seconds is not None else "",
            "cpu_mean_ms_per_image": seconds * 10 if seconds is not None else "",
            "cpu_ratio_vs_A": seconds / timing["seconds_per_model"]["A_RAW"] if seconds is not None else "",
        })

    q3 = rows(SOURCE / "q3-sintesi.csv")
    q3_slano = {row["indicator"]: row for row in rows(EVIDENCE / "emilio/giorno-09-affidabilita-sintesi.csv")}
    require(len(q3) == 4 and {row["indicator"] for row in q3} == set(q3_slano), "Indicatori Q3 diversi")
    mean = global_by_method["C_MEAN"]
    full_risk = (int(mean["fp"]) + int(mean["fn"])) / int(mean["valid_pixels"])
    q3_comparison = []
    for row in q3:
        indicator = row["indicator"]
        if indicator != "casuale_atteso":
            cutoff = protocol["optional_extension_proposal"]["max_retained_scores_from_slano"][indicator]
            close(row["slano_cutoff"], cutoff, f"Taglio Q3 {indicator}")
            close(q3_slano[indicator]["max_retained_score"], cutoff, "Taglio Slano")
        close(float(row["risk"]) * float(row["coverage"]),
              full_risk * (1 - float(row["error_capture"])), "Identità rischio/copertura")
        q3_comparison.append({
            "indicator": indicator, "fixed_slano_cutoff": row["slano_cutoff"],
            "slano_auroc": float(q3_slano[indicator]["auroc"]), "lokrum_auroc": float(row["auroc"]),
            "slano_aurc": float(q3_slano[indicator]["aurc"]), "lokrum_aurc": float(row["aurc"]),
            "slano_coverage": float(q3_slano[indicator]["coverage"]),
            "lokrum_coverage": float(row["coverage"]), "lokrum_risk": float(row["risk"]),
            "lokrum_risk_delta_vs_full_pp": 100 * (float(row["risk"]) - full_risk),
        })
    curves = rows(SOURCE / "q3-curve.csv")
    require(len(curves) == 400, "Curve Q3 incomplete")
    for row in curves:
        close(float(row["risk"]) * float(row["coverage"]),
              full_risk * (1 - float(row["error_capture"])), "Identità sulla curva Q3")

    replay = load_json(SOURCE / "replay-colab.json")
    require(replay["status"] == "PASSED" and replay["coordinates_match_daniel"], "Replay non confermato")
    require(sum(row["changed_pixels"] for row in replay["methods"].values()) == 11, "Differenze Colab")
    require(all(row["valid_pixels_changed"] == 0 and not any(row["count_delta"].values())
                for row in replay["methods"].values()), "Effetto Colab sui conteggi")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUTPUT / "confronto-e-costi.csv", comparison)
    write_csv(OUTPUT / "trasferimento-q3.csv", q3_comparison)
    inputs = [SOURCE / name for name in checked_hashes] + [SOURCE / "verifica.json", SOURCE / "replay-colab.json",
        ROOT / "configs/final_protocol.json", timing_path, EVIDENCE / "emilio/giorno-10-slano-ABC.csv",
        EVIDENCE / "emilio/giorno-09-affidabilita-sintesi.csv", Path(__file__)]
    report = {
        "status": "PASSED", "responsabile": "Daniel Spedicato",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": platform.python_version(), "dipendenze": "Sola libreria standard",
        "ambito": "Ricontrollo aritmetico dei CSV consegnati, senza lettura delle maschere di riferimento",
        "righe_per_immagine": len(per_image), "righe_per_dominio": len(domain_rows),
        "curve_q3": len(curves), "file_emilio_con_hash_verificato": len(checked_hashes),
        "file_congelati_verificati": len(protocol["source_sha256_LF"]),
        "rischio_C_MEAN_senza_astensione": full_risk,
        "pixel_colab_diversi_validi_secondo_emilio": 0,
        "limiti": ["Nessuna nuova rasterizzazione o rilettura delle 500 maschere",
                   "Conferma sulla validità degli 11 pixel Colab fornita dal controllo di Emilio"],
        "nuovi_addestramenti": 0, "nuove_inferenze": 0,
        "input_sha256_LF": {path.relative_to(ROOT).as_posix(): digest(path, normalize=path.suffix != ".jpg") for path in inputs},
        "output_sha256_LF": {name: digest(OUTPUT / name, normalize=True) for name in ("confronto-e-costi.csv", "trasferimento-q3.csv")},
    }
    (OUTPUT / "verifica.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASSED: {OUTPUT.relative_to(ROOT).as_posix()}/verifica.json")


if __name__ == "__main__":
    main()
