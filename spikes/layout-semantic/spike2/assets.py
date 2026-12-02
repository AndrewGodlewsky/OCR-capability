"""Independent asset checks, executed before parsing input."""

import hashlib
import json
import re
from pathlib import Path, PurePosixPath


def local_path(root: Path, name: str) -> Path:
    parts = PurePosixPath(name)
    if not name or parts.is_absolute() or ".." in parts.parts or ":" in name or "\\" in name:
        raise ValueError("invalid asset path")
    root = root.resolve()
    candidate = root.joinpath(*parts.parts)
    if not candidate.resolve().is_relative_to(root):
        raise ValueError("asset path escapes root")
    if any(p.is_symlink() for p in [candidate, *candidate.parents] if p != root):
        raise ValueError("symlink asset path")
    return candidate


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def entries(manifest: Path, provider: str) -> tuple[list[dict], str]:
    raw = manifest.read_bytes()
    data = json.loads(raw)
    if data.get("version") != 1 or provider not in data.get("providers", {}):
        raise ValueError("unknown provider or manifest version")
    selected = data["providers"][provider]
    if not isinstance(selected, list) or not selected:
        raise ValueError("empty provider asset set")
    seen = set()
    for item in selected:
        if (
            item["path"] in seen
            or not re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
            or type(item["size"]) is not int
            or item["size"] <= 0
        ):
            raise ValueError("invalid asset manifest entry")
        seen.add(item["path"])
    return selected, hashlib.sha256(raw).hexdigest()


def verify(manifest: Path, root: Path, provider: str) -> str:
    selected, manifest_hash = entries(manifest, provider)
    for item in selected:
        path = local_path(root, item["path"])
        if not path.is_file() or path.stat().st_size != item["size"]:
            raise ValueError(f"missing or changed asset: {item['path']}")
        if digest(path) != item["sha256"]:
            raise ValueError(f"changed asset checksum: {item['path']}")
    return manifest_hash
