"""Verify explicit local artifacts before opening documents or importing model code."""

import hashlib
import json
from pathlib import Path


def verify_assets(manifest, directory):
    root = Path(directory).resolve(strict=True)
    records = json.loads(Path(manifest).read_text(encoding="utf-8"))["files"]
    hashes = {}
    for record in records:
        name = record["path"]
        path = (root / name).resolve()
        if not path.is_relative_to(root) or path == root or name in hashes:
            raise ValueError("invalid asset path")
        if not path.is_file() or path.stat().st_size != record["size"]:
            raise ValueError(f"missing or wrong-sized asset: {name}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != record["sha256"]:
            raise ValueError(f"asset checksum mismatch: {name}")
        hashes[name] = digest
    return hashes
