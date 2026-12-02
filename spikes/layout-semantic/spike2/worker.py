"""Single local parser job. Container ownership supplies the hard deadline."""

import json
import os
import sys
import time
from pathlib import Path

from .assets import verify


def run(job: dict, manifest: Path, asset_root: Path) -> dict:
    if not isinstance(job, dict) or set(job) != {"provider", "input"}:
        raise ValueError("job requires only provider and input")
    provider, source = job["provider"], job["input"]
    if provider not in {"native", "docling"}:
        raise ValueError("unknown provider")
    if not isinstance(source, str) or "://" in source:
        raise ValueError("input must be local")
    started = time.monotonic()
    manifest_hash = None
    if provider == "docling":
        manifest_hash = verify(manifest, asset_root, provider)
        from .parsers.docling import read_document
    else:
        from .parsers.native import read_document
    result = read_document(Path(source), {"asset_root": str(asset_root)})
    result["measurement"] = {
        "seconds": time.monotonic() - started,
        "asset_manifest_sha256": manifest_hash,
    }
    return result


def main():
    # Reserve the non-inheritable result descriptor before importing provider libraries.
    # Leave fd 1 on stderr through shutdown, including cached loggers and native buffers.
    with os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n") as output:
        os.dup2(2, 1)
        import resource

        raw = sys.stdin.buffer.read(4097)
        if len(raw) > 4096:
            raise ValueError("job exceeds 4 KiB")
        result = run(json.loads(raw), Path("/app/trusted-assets.json"), Path("/models"))
        result["measurement"]["process_peak_rss_kib"] = resource.getrusage(
            resource.RUSAGE_SELF
        ).ru_maxrss
        try:
            result["measurement"]["cgroup_peak_bytes"] = int(
                Path("/sys/fs/cgroup/memory.peak").read_text()
            )
        except (OSError, ValueError):
            result["measurement"]["cgroup_peak_bytes"] = None
        output.write(json.dumps(result, ensure_ascii=False, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
