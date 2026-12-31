"""Controlla bozza e prova incrociata di Emilio senza eseguire il modello.

Verifica i valori delle tabelle rispetto ai CSV ufficiali e l'identità del
notebook incluso nell'avvio condiviso. Le firme e il numero di pagine del
documento impaginato richiedono verifiche distinte da parte degli studenti.
L'opzione --pdf-tools abilita il controllo dei PDF con un lettore isolato.
"""

import argparse
import ast
import csv
import hashlib
import json
import platform
import re
import subprocess
import sys
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "Documenti/evidenze"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha_lf(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def table(path, key):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row[key]: row for row in csv.DictReader(stream)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path("Documenti/evidenze/daniel/giorno-14-revisione-consegna-emilio.json"))
    parser.add_argument("--pdf-tools", type=Path, help="Cartella isolata con PyMuPDF per leggere i PDF senza rigenerarli")
    args = parser.parse_args()
    draft = ROOT / "Documenti/relazione-bozza.md"
    text = draft.read_text(encoding="utf-8")
    peer_path = EVIDENCE / "emilio/giorno-14-notebook-verifica.json"
    peer = load(peer_path)
    official = load(EVIDENCE / "emilio/giorno-12-lokrum/verifica.json")
    require(peer["status"] == "PASSED" and peer["images"] == 100, "Prova incrociata incompleta")
    require(peer["identical_probability_maps"] == peer["identical_binary_masks"] == 500,
            "Output della prova diversi dal riferimento")
    require(peer["max_abs_probability_difference"] == peer["changed_mask_pixels"] == 0, "Replay non esatto")
    require(peer["additional_trainings"] == peer["optimizer_updates"] == 0, "Prova con aggiornamenti")
    require(peer["replay_device"] == "cpu" and not peer["colab_execution_in_this_check"], "Ambito della prova diverso")
    for name, expected in peer["day12_result_artifacts_matched_sha256"].items():
        path = EVIDENCE / "emilio/giorno-12-lokrum" / name
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.suffix == ".jpg" else sha_lf(path)
        require(actual == expected == official["artifact_sha256"][name], f"Risultato diverso: {name}")
    notebook_path = ROOT / peer["notebook"]
    require(sha_lf(notebook_path) == peer["notebook_sha256_LF"], "Notebook diverso dalla prova di Emilio")
    notebook = load(notebook_path)
    code = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    require(len(code) == peer["code_cells_executed"] == 6, "Numero di celle diverso")
    for cell in code:
        ast.parse("".join(cell["source"]))
    startup = ROOT / "outputs/colab/avvio-lokrum-ABC.zip"
    parts = load(Path(str(startup) + ".parts.json"))
    require(parts["archive_sha256"] == peer["startup_archive_sha256"], "Avvio diverso da quello provato")
    with zipfile.ZipFile(startup) as archive:
        packaged = archive.read("code/" + peer["notebook"]).replace(b"\r\n", b"\n")
        require(hashlib.sha256(packaged).hexdigest() == peer["notebook_sha256_LF"], "Notebook confezionato diverso")

    test = table(EVIDENCE / "emilio/giorno-12-lokrum/globali.csv", "method")
    validation = table(EVIDENCE / "emilio/giorno-10-slano-ABC.csv", "method")
    names = {"A RAW": "A_RAW", "B Enhanced": "B_ENHANCED", "C RAW": "C_RAW",
             "C Enhanced": "C_ENHANCED", "C media": "C_MEAN", "Tutto-rifiuto": "ALL_DEBRIS"}
    checked = 0
    for line in text.splitlines():
        cells = [part.strip() for part in line.split("|")[1:-1]]
        if len(cells) != 8 or cells[0] not in names:
            continue
        method = names[cells[0]]
        expected = [f"{float(validation[method]['iou']):.4f}"]
        expected += [f"{float(test[method][key]):.4f}" for key in ("iou", "dice", "precision", "recall")]
        expected += [f"{100 * float(test[method][key]):.2f}%" for key in ("bio_fp_rate", "robot_fp_rate")]
        require(cells[1:] == [item.replace(".", ",") for item in expected], f"Tabella della bozza diversa: {method}")
        checked += 1
    require(checked == 6, "Tabella principale della bozza incompleta")

    latex = ROOT / "Documenti/relazione-seaclear.tex"
    latex_checked = 0
    if latex.exists():
        for line in latex.read_text(encoding="utf-8").splitlines():
            if "&" not in line:
                continue
            cells = [part.strip().replace("\\%", "%") for part in line.removesuffix("\\\\").strip().split("&")]
            # La tabella principale ha otto colonne; le altre tabelle non
            # vanno confuse con il confronto scientifico A/B/C completo.
            if len(cells) != 8 or cells[0] not in names:
                continue
            method = names[cells[0]]
            expected = [f"{float(validation[method]['iou']):.4f}"]
            expected += [f"{float(test[method][key]):.4f}" for key in ("iou", "dice", "precision", "recall")]
            expected += [f"{100 * float(test[method][key]):.2f}%" for key in ("bio_fp_rate", "robot_fp_rate")]
            require(cells[1:] == [item.replace(".", ",") for item in expected], f"Tabella LaTeX diversa: {method}")
            latex_checked += 1
        require(latex_checked == 6, "Tabella principale LaTeX incompleta")

    docs = [draft, ROOT / "README.md", EVIDENCE / "emilio/giorno-14-prova-notebook.md"]
    final_docs = [ROOT / "Documenti/consegna.md", ROOT / "Documenti/demo.md", EVIDENCE / "daniel/nota-individuale.md"]
    # La revisione del giorno 14 resta utilizzabile anche in un checkout
    # precedente ai materiali finali. Se presenti, si controllano insieme.
    docs += [path for path in final_docs if path.exists()]
    links = 0
    for path in docs:
        for value in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            relative = unquote(value.split("#")[0])
            if relative and "://" not in relative:
                require((path.parent / relative).exists(), f"Collegamento mancante: {path.name}: {relative}")
                links += 1
    note_words = None
    demo_seconds = None
    if all(path.exists() for path in final_docs):
        note_words = len(re.findall(r"\b[\w]+\b", final_docs[2].read_text(encoding="utf-8")))
        require(200 <= note_words <= 320, "Nota individuale fuori dalla lunghezza indicativa concordata")
        schedule = re.findall(r"\| (\d+):(\d{2})–(\d+):(\d{2}) \|", final_docs[1].read_text(encoding="utf-8"))
        previous = 0
        for sm, ss, em, es in schedule:
            start, end = int(sm) * 60 + int(ss), int(em) * 60 + int(es)
            require(start == previous and end > start, "Intervalli della demo non contigui")
            previous = end
        require(len(schedule) == 7 and previous == 180, "Scaletta diversa da tre minuti previsti")
        demo_seconds = previous
    pdf_info = None
    pdf_paths = []
    if args.pdf_tools is not None:
        # Il lettore serve solo a questa verifica; non si aggiunge alcuna
        # dipendenza all'ambiente usato per il modello o alle corse congelate.
        sys.path.insert(0, str((ROOT / args.pdf_tools).resolve()))
        import pymupdf

        report_path = ROOT / "output/pdf/relazione-seaclear.pdf" if latex.exists() else ROOT / "output/pdf/seaclear-relazione.pdf"
        notes_path = ROOT / "output/pdf/seaclear-note-individuali.pdf"
        normalize = lambda value: " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))
        with pymupdf.open(report_path) as document:
            require(6 <= document.page_count <= 8, "Relazione fuori dal limite di 6–8 pagine")
            for page in document:
                require(abs(page.rect.width - 595.28) < .1 and abs(page.rect.height - 841.89) < .1,
                        "Relazione non in formato A4")
            report_pages = document.page_count
        with pymupdf.open(notes_path) as document:
            require(document.page_count == 1, "Le due note non sono nella stessa pagina")
            page = document[0]
            require(abs(page.rect.width - 595.28) < .1 and abs(page.rect.height - 841.89) < .1,
                    "Note non in formato A4")
            notes_match = {}
            for number, person in enumerate(("emilio", "daniel")):
                half = pymupdf.Rect(0, number * page.rect.height / 2,
                                    page.rect.width, (number + 1) * page.rect.height / 2)
                source = (EVIDENCE / person / "nota-individuale.md").read_text(encoding="utf-8")
                matched = normalize(source) in normalize(page.get_text(clip=half))
                require(matched, f"Nota incompleta o fuori dalla propria metà pagina: {person}")
                notes_match[person] = matched
        pdf_info = {"reader": "PyMuPDF", "version": pymupdf.__version__, "report_pages": report_pages,
                    "report_path": report_path.relative_to(ROOT).as_posix(),
                    "notes_pages": 1, "each_note_matches_source_in_own_half": notes_match}
        pdf_paths = [report_path, notes_path, ROOT / "Documenti/figure/lokrum-rischio-copertura.png"]
    output = (ROOT / args.output).resolve()
    require(output.is_relative_to((EVIDENCE / "daniel").resolve()), "Salvare il controllo nelle evidenze di Daniel")
    result = {"status": "PASSED", "responsabile": "Daniel Spedicato",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
        "git_base": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "main_table_rows_checked": checked, "peer_artifact_hashes_checked": 7,
        "latex_main_table_rows_checked": latex_checked,
        "notebook_code_cells_parsed": len(code), "packaged_notebook_matches_source": True,
        "local_links_checked": links, "new_inference": False, "new_training": False,
        "individual_note_word_count": note_words, "planned_demo_seconds": demo_seconds,
        "joint_demo_performed": False, "final_page_count_checked": pdf_info is not None,
        "pdf_checks": pdf_info,
        "limits": ["La nuova esecuzione nel kernel è attestata dal rapporto di Emilio, non rieseguita da Daniel",
                   "Conferme personali e prova effettiva della demo non certificate da questo controllo"],
        "pdf_artifact_sha256": {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                                for path in pdf_paths},
        "sha256_LF": {path.relative_to(ROOT).as_posix(): sha_lf(path) for path in
            [*docs, *([latex] if latex.exists() else []), peer_path, notebook_path, Path(__file__)]}}
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PASSED: {output.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
