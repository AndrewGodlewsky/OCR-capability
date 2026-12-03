"""One contained document workload. stdout is reserved before provider imports."""

import json
import os
import re
import sys
import time
from pathlib import Path


def validate_job(job):
    if not isinstance(job, dict) or set(job) - {
        "gpu",
        "reread",
        "confidence",
        "domain",
        "runtime_image",
    }:
        raise ValueError("invalid job options")
    if any(
        type(v) is not bool for k, v in job.items() if k not in {"domain", "runtime_image"}
    ) or job.get("domain", "unknown") not in {"unknown", "fictional-v1"}:
        raise ValueError("invalid job options")
    if "runtime_image" in job and (
        not isinstance(job["runtime_image"], str)
        or not re.fullmatch(r"sha256:[a-f0-9]{64}", job["runtime_image"])
    ):
        raise ValueError("immutable runtime image required")
    if job.get("confidence") and "runtime_image" not in job:
        raise ValueError("confidence needs host-resolved runtime image")
    return job


def main():
    result_fd = os.dup(sys.stdout.fileno())
    os.set_inheritable(result_fd, False)
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    started = time.monotonic()
    from .assets import verify_assets
    from .contract import loads, prepare

    raw = sys.stdin.buffer.read(128 * 1024 + 1)
    if len(raw) > 128 * 1024:
        raise ValueError("job exceeds limit")
    job = validate_job(loads(raw or "{}"))
    schema = loads(Path("/schema.json").read_bytes())
    prepare(schema)
    hashes = verify_assets("/app/trusted-assets.json", "/models")
    from .document import read_document
    from .engine import local_engine
    from .extraction import extract_document
    from .measurement import sample_vram

    document = read_document(Path("/input.pdf"), Path("/tmp/pages"))
    with (
        sample_vram(job.get("gpu", False)) as gpu_measurement,
        local_engine(job.get("gpu", False)) as engine,
    ):
        result = extract_document(document, schema, engine, reread=job.get("reread", False))
    if job.get("confidence"):
        from .benchmark import inventory
        from .confidence import attach_confidence
        from .provenance import confidence_signature, runtime_inventory

        artifact_path = Path("/confidence.json")
        if artifact_path.stat().st_size > 1024 * 1024:
            raise ValueError("confidence artifact exceeds limit")
        signature = confidence_signature(
            inventory(Path("/app")),
            loads(Path("/app/trusted-assets.json").read_bytes()),
            job.get("gpu", False),
            job.get("reread", False),
            job["runtime_image"],
            runtime_inventory("/app"),
        )
        attach_confidence(
            result["fields"],
            loads(artifact_path.read_bytes()),
            signature,
            job.get("domain", "unknown"),
        )
    result["document"] = document
    result["model_hashes"] = hashes
    result["wall_seconds"] = time.monotonic() - started
    import resource

    result["measurement"] = {
        **gpu_measurement,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "child_peak_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
    }
    memory = Path("/sys/fs/cgroup/memory.peak")
    if memory.exists():
        result["measurement"]["cgroup_peak_bytes"] = int(memory.read_text())
    with os.fdopen(result_fd, "w", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main()
