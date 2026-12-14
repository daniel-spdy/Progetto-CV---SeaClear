#!/usr/bin/env python3
"""Scarica un piccolo subset FLSea Stereo con la sola libreria standard."""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import sys
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


DATASET = "viseaonlab/flsea-stereo"
VERSION = 5
STEP = 6
RETRIES = 2
BASE_URL = "https://www.kaggle.com/api/v1/datasets/download/" + DATASET + "/"
CALIBRATION = "calibration/calibration/dive1_2025_recalc.yaml"
MAX_FILE_BYTES = 32 * 1024 * 1024
TIFF_HEADERS = (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")


class StopDownload(RuntimeError):
    """Richiesta rifiutata o risposta incompatibile: non riprovare in automatico."""


class RetryableDownload(RuntimeError):
    """Trasferimento incompleto: si puo riprovare."""


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def source_url(remote_path):
    return BASE_URL + quote(remote_path, safe="") + "?datasetVersionNumber=5"


def planned_files(count=30, left_only=False, with_depth=False):
    """Restituisce percorsi originali, mantenuti anche nella cartella locale."""
    if not 1 <= count <= 60:
        raise ValueError("Il numero di fotogrammi deve essere fra 1 e 60.")
    paths = [CALIBRATION]
    cameras = ("LFT",) if left_only else ("LFT", "RGT")
    for index in range(STEP, count * STEP + 1, STEP):
        for camera in cameras:
            paths.append(
                f"canyon1/canyon1/imgs/{camera}/{camera}_01_{index:06d}.tif"
            )
        if with_depth:
            paths.append(
                f"canyon1/canyon1/depth/LFT/LFT_01_{index:06d}_abs_depth.tif"
            )
    return paths


def validate_prefix(remote_path, prefix):
    start = prefix.lstrip().lower()
    if start.startswith((b"<!doctype html", b"<html", b"<head", b"<body")):
        raise StopDownload("Il servizio ha restituito HTML: possibile login o quota.")
    if remote_path.endswith(".tif"):
        if prefix[:4] not in TIFF_HEADERS:
            raise StopDownload("La risposta non ha un header TIFF valido.")
    elif not prefix.lstrip().startswith(b"%YAML:"):
        raise StopDownload("La risposta non e il file YAML di calibrazione atteso.")


def file_digest(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def cached_file_valid(path, remote_path, record):
    if not record or record.get("status") not in ("downloaded", "cached"):
        return False
    if record.get("source_url") != source_url(remote_path):
        return False
    if not path.is_file() or path.stat().st_size != record.get("bytes"):
        return False
    try:
        with path.open("rb") as stream:
            validate_prefix(remote_path, stream.read(4096))
        size, digest = file_digest(path)
    except (OSError, StopDownload):
        return False
    return size == record.get("bytes") and digest == record.get("sha256")


def save_manifest(output, manifest):
    manifest["updated_at_utc"] = utc_now()
    target = output / "manifest.json"
    temporary = output / "manifest.json.part"
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, target)


def load_manifest(output):
    path = output / "manifest.json"
    if path.exists():
        with path.open(encoding="utf-8") as stream:
            manifest = json.load(stream)
        metadata = manifest.get("dataset", {})
        if metadata.get("id") != DATASET or metadata.get("version") != VERSION:
            raise ValueError("Il manifest esistente appartiene a un altro dataset/versione.")
        if not isinstance(manifest.get("files"), dict):
            raise ValueError("Il manifest esistente non contiene una lista di file valida.")
        return manifest
    return {
        "schema_version": 1,
        "dataset": {
            "id": DATASET,
            "version": VERSION,
            "license": "CC BY-NC-SA 4.0",
            "license_url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
            "source": "https://www.kaggle.com/datasets/" + DATASET,
            "metadata_source": "https://www.kaggle.com/api/v1/datasets/view/" + DATASET,
            "paper": "https://doi.org/10.1002/rob.70291",
            "metadata_checked_on": "2026-10-17",
            "download_base": BASE_URL,
            "hash_note": "SHA-256 calcolato localmente; non e un checksum degli autori.",
        },
        "created_at_utc": utc_now(),
        "files": {},
    }


def fetch_file(remote_path, destination, timeout=45.0):
    """Tre tentativi massimi: uno iniziale e due retry su errori transitori."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".part")
    last_error = None
    try:
        for attempt in range(1, RETRIES + 2):
            temporary.unlink(missing_ok=True)
            try:
                request = Request(
                    source_url(remote_path),
                    headers={
                        "Accept": "application/octet-stream",
                        "User-Agent": "ComputerVision-FLSea-subset/1.0",
                    },
                )
                with urlopen(request, timeout=timeout) as response:
                    final = urlsplit(response.geturl())
                    if final.hostname in ("accounts.google.com", "accounts.kaggle.com"):
                        raise StopDownload("Il servizio ha richiesto un login.")
                    if any(word in final.path.lower() for word in ("/login", "/signin")):
                        raise StopDownload("Il servizio ha richiesto un login.")
                    mime = response.headers.get("Content-Type", "").lower()
                    if "html" in mime or "json" in mime:
                        raise StopDownload(
                            "Ricevuta una pagina HTML/JSON al posto dei dati: "
                            "possibile login, quota o messaggio del servizio."
                        )
                    advertised = response.headers.get("Content-Length")
                    expected = int(advertised) if advertised and advertised.isdigit() else None
                    if expected is not None and expected > MAX_FILE_BYTES:
                        raise StopDownload("File piu grande del limite previsto per un TIFF/YAML.")
                    first = response.read(4096)
                    if not first:
                        raise RetryableDownload("Risposta vuota.")
                    validate_prefix(remote_path, first)
                    digest = hashlib.sha256()
                    size = 0
                    with temporary.open("wb") as stream:
                        chunk = first
                        while chunk:
                            size += len(chunk)
                            if size > MAX_FILE_BYTES:
                                raise StopDownload("Risposta oltre il limite di dimensione previsto.")
                            stream.write(chunk)
                            digest.update(chunk)
                            chunk = response.read(1024 * 1024)
                        stream.flush()
                        os.fsync(stream.fileno())
                    if expected is not None and size != expected:
                        raise RetryableDownload(
                            f"Trasferimento incompleto: {size} byte invece di {expected}."
                        )
                os.replace(temporary, destination)
                return {
                    "source_url": source_url(remote_path),
                    "bytes": size,
                    "sha256": digest.hexdigest(),
                    "status": "downloaded",
                    "attempts": attempt,
                    "checked_at_utc": utc_now(),
                }
            except HTTPError as error:
                if error.code in (401, 403, 429):
                    raise StopDownload(
                        f"HTTP {error.code}: accesso rifiutato, login o quota. "
                        "Download interrotto; verificare la pagina ufficiale."
                    ) from error
                if error.code < 500:
                    raise StopDownload(
                        f"HTTP {error.code}: file non disponibile; download interrotto."
                    ) from error
                last_error = error
            except (URLError, TimeoutError, ConnectionError, http.client.IncompleteRead,
                    RetryableDownload) as error:
                last_error = error
            if attempt <= RETRIES:
                print(f"  Trasferimento interrotto; nuovo tentativo {attempt}/{RETRIES}.",
                      file=sys.stderr)
                time.sleep(0.5 * attempt)
        raise RetryableDownload(
            f"Download fallito dopo {RETRIES + 1} tentativi: {last_error}"
        )
    finally:
        temporary.unlink(missing_ok=True)


def bounded_count(value):
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Usare un numero intero fra 1 e 60.") from error
    if not 1 <= number <= 60:
        raise argparse.ArgumentTypeError("Il numero deve essere fra 1 e 60.")
    return number


def positive_timeout(value):
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Il timeout deve essere un numero positivo.") from error
    if not 0 < number < float("inf"):
        raise argparse.ArgumentTypeError("Il timeout deve essere finito e maggiore di zero.")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Scarica fino a 60 coppie FLSea canyon1, versione 5, con passo fisso 6.",
        epilog="Solo libreria standard Python 3.9+. Nessuna credenziale viene letta.",
    )
    parser.add_argument("--output", required=True, type=Path,
                        help="Cartella dei dati e del manifest.json.")
    parser.add_argument("--count", type=bounded_count, default=30,
                        help="Numero di istanti/coppie (1–60; default: 30).")
    parser.add_argument("--left-only", action="store_true",
                        help="Scarica solo le viste sinistre, per P08.")
    parser.add_argument("--with-depth", action="store_true",
                        help="Aggiunge le mappe depth sinistre; la calibrazione e sempre inclusa.")
    parser.add_argument("--timeout", type=positive_timeout, default=45.0,
                        help="Timeout in secondi delle operazioni di rete (default: 45).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Mostra il piano senza rete e senza creare file.")
    args = parser.parse_args(argv)
    paths = planned_files(args.count, args.left_only, args.with_depth)
    rgb_count = args.count * (1 if args.left_only else 2)
    depth_count = args.count if args.with_depth else 0
    estimate_mb = (rgb_count * 2787132 + depth_count * 2500000 + 1229) / 1000000
    print(f"FLSea Stereo v{VERSION} | CC BY-NC-SA 4.0 | canyon1")
    print(f"{rgb_count} RGB, {depth_count} depth e 1 calibrazione; "
          f"indici 000006–{args.count * STEP:06d}, passo {STEP}.")
    print(f"Volume indicativo: circa {estimate_mb:.0f} MB; "
          "la dimensione delle depth varia. Non e un tempo di download.")
    print(f"Cartella: {args.output}")
    if args.dry_run:
        print("Primo RGB:", paths[1])
        print("Ultimo file:", paths[-1])
        print("Esempio URL:", source_url(paths[1]))
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    try:
        manifest = load_manifest(args.output)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        print(f"Manifest non leggibile: {error}", file=sys.stderr)
        return 1
    manifest["subset"] = {
        "scene": "canyon1", "count": args.count, "step": STEP,
        "left_only": args.left_only, "with_depth": args.with_depth,
        "first_index": STEP, "last_index": args.count * STEP,
        "estimated_download_mb": round(estimate_mb, 1),
    }
    manifest["requested_files"] = paths
    manifest["complete"] = False
    for remote in paths:
        manifest["files"].setdefault(remote, {
            "source_url": source_url(remote), "status": "pending",
            "bytes": None, "sha256": None,
        })
    save_manifest(args.output, manifest)
    current = None
    try:
        for position, remote in enumerate(paths, 1):
            current = remote
            destination = args.output / remote
            record = manifest["files"].get(remote)
            if cached_file_valid(destination, remote, record):
                record["status"] = "cached"
                record["checked_at_utc"] = utc_now()
                print(f"[{position}/{len(paths)}] Gia valido: {remote}")
            else:
                print(f"[{position}/{len(paths)}] Scarico: {remote}", flush=True)
                manifest["files"][remote] = fetch_file(remote, destination, args.timeout)
            save_manifest(args.output, manifest)
        manifest["complete"] = True
        save_manifest(args.output, manifest)
    except (StopDownload, RetryableDownload, OSError) as error:
        if current is not None:
            manifest["files"][current] = {
                "source_url": source_url(current),
                "status": "stopped" if isinstance(error, StopDownload) else "failed",
                "bytes": None, "sha256": None, "error": str(error),
                "checked_at_utc": utc_now(),
            }
        save_manifest(args.output, manifest)
        print(f"Interrotto: {error}\n"
              "I file completati restano disponibili. Ripetere lo stesso comando per riprendere.",
              file=sys.stderr)
        return 2 if isinstance(error, StopDownload) else 1
    except KeyboardInterrupt:
        if current is not None:
            manifest["files"][current]["status"] = "interrupted"
        save_manifest(args.output, manifest)
        print("Interrotto. Ripetere lo stesso comando per riprendere.", file=sys.stderr)
        return 130
    print(f"Completato. Provenienza, byte e SHA-256: {args.output / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
