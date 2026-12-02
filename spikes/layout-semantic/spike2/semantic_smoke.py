"""Contained scalar diagnostic over a locally saved parser record and schema."""

import hashlib
import json
import time
from pathlib import Path

from .assets import digest, verify
from .engine import generate, local_engine
from .semantic import admit, interpret, prompt_for


def main():
    started = time.monotonic()
    manifest_hash = verify(Path("/app/trusted-assets.json"), Path("/models"), "nuextract")
    schema_path, input_path = Path("/schema.json"), Path("/document.json")
    if schema_path.stat().st_size > 128 * 1024 or input_path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("diagnostic input too large")
    schema = admit(json.loads(schema_path.read_text()))
    document = json.loads(input_path.read_text())
    # No packet/continuation inference in this first vertical slice.
    if len(document["pages"]) != 1:
        raise ValueError("initial scalar diagnostic requires exactly one page")
    text = document["pages"][0]["text"]
    prompt = prompt_for(schema, text)
    with local_engine("nuextract"):
        response = generate(prompt)
    result = interpret(response, schema, text)
    result["canonical_text"] = text
    result["source_sha256"] = document["source_sha256"]
    result["provenance"] = {
        "arm": "docling-nuextract-scalar-v1",
        "asset_manifest_sha256": manifest_hash,
        "parser_record_sha256": digest(input_path),
        "schema_sha256": digest(schema_path),
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "engine_inventory_sha256": digest(Path("/app/engine.sha256")),
    }
    result["measurement"] = {
        "seconds": time.monotonic() - started,
        "cgroup_peak_bytes": int(Path("/sys/fs/cgroup/memory.peak").read_text()),
    }
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
