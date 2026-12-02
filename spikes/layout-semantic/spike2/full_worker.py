"""Local full-schema batch worker; stdout is an unapproved candidate record."""

import json
import time
from pathlib import Path

from .assets import digest, verify
from .engine import generate, local_engine, token_count
from .extraction import extract
from .mapping import prepare
from .projection import strict_json


def main():
    started = time.monotonic()
    manifest_hash = verify(Path("/app/trusted-assets.json"), Path("/models"), "nuextract")
    schema_path, input_path = Path("/schema.json"), Path("/document.json")
    if schema_path.stat().st_size > 128 * 1024 or input_path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("worker input too large")
    schema = prepare(strict_json(schema_path.read_text()))["schema"]
    document = strict_json(input_path.read_text())
    with local_engine("nuextract"):
        result = extract(schema, document, generate, token_count)
    result["provenance"] = {
        "arm": result["version"],
        "asset_manifest_sha256": manifest_hash,
        "parser_record_sha256": digest(input_path),
        "schema_sha256": digest(schema_path),
        "engine_inventory_sha256": digest(Path("/app/engine.sha256")),
    }
    result["measurement"] = {
        "seconds": time.monotonic() - started,
        "cgroup_peak_bytes": int(Path("/sys/fs/cgroup/memory.peak").read_text()),
    }
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
