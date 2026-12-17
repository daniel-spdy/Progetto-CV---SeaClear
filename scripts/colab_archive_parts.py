"""Divide e ricompone ZIP Colab mantenendo esattamente i byte originali.

Le parti e le loro impronte restano accanto allo ZIP in outputs/colab/.
La ricomposizione non sovrascrive un archivio esistente con contenuto diverso.
"""

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def split_archive(archive):
    archive = Path(archive).resolve()
    manifest = archive.with_suffix(".zip.parts.json")
    if manifest.exists():
        raise ValueError("La suddivisione esiste gia.")
    expected = archive.with_suffix(".zip.sha256").read_text().split()[0]
    if sha256(archive) != expected:
        raise ValueError("Archivio diverso dal suo SHA.")
    parts = []
    with archive.open("rb") as stream:
        number = 1
        while payload := stream.read(80_000_000):
            part = archive.with_name(archive.name + f".part{number:03}")
            with part.open("xb") as target:
                target.write(payload)
            parts.append({"name": part.name, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()})
            number += 1
    result = {"archive_name": archive.name, "archive_bytes": archive.stat().st_size,
              "archive_sha256": expected, "parts": parts}
    manifest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return manifest


def restore_archive(manifest, output=None):
    manifest = Path(manifest).resolve()
    record = json.loads(manifest.read_text(encoding="utf-8"))
    if Path(record["archive_name"]).name != record["archive_name"]:
        raise ValueError("Nome archivio non valido.")
    output = Path(output).resolve() if output else manifest.parent / record["archive_name"]
    if output.exists():
        if sha256(output) != record["archive_sha256"]:
            raise ValueError("Destinazione gia presente con contenuto diverso.")
        return output
    temporary = output.with_name(output.name + ".ripristino.tmp")
    if temporary.exists():
        raise ValueError("File temporaneo gia presente.")
    try:
        with temporary.open("xb") as target:
            for entry in record["parts"]:
                part = (manifest.parent / entry["name"]).resolve()
                if part.parent != manifest.parent or part.stat().st_size != entry["bytes"] or sha256(part) != entry["sha256"]:
                    raise ValueError("Parte alterata o percorso non valido.")
                with part.open("rb") as source:
                    for block in iter(lambda: source.read(1024 * 1024), b""):
                        target.write(block)
        if temporary.stat().st_size != record["archive_bytes"] or sha256(temporary) != record["archive_sha256"]:
            raise ValueError("Archivio ricomposto diverso dall'originale.")
        temporary.rename(output)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("split", "restore"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(split_archive(args.path) if args.command == "split" else restore_archive(args.path, args.output))
