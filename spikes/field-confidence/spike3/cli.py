"""Host entry point: schema/PDF admission and a fresh offline document container."""

import argparse
import json
import subprocess
from pathlib import Path

from .container_runtime import docker_environment, run_container
from .contract import loads, prepare


def image_id(tag):
    return subprocess.check_output(
        ["docker", "image", "inspect", tag, "--format", "{{.Id}}"],
        text=True,
        env=docker_environment(),
    ).strip()


def execute(
    pdf,
    schema_path,
    models,
    out,
    gpu=True,
    reread=False,
    image=None,
    confidence=None,
    domain="unknown",
    model_volume=None,
):
    pdf, schema_path, models, out = (Path(p).resolve() for p in (pdf, schema_path, models, out))
    if schema_path.stat().st_size > 128 * 1024 or pdf.stat().st_size > 25 * 1024 * 1024:
        raise ValueError("input exceeds admission limit")
    prepare(loads(schema_path.read_bytes()))
    out.mkdir(parents=True, exist_ok=False)
    image = image or image_id("docjson-confidence:dev" if gpu else "docjson-confidence-cpu:dev")
    mounts = [(pdf, "/input.pdf"), (schema_path, "/schema.json")]
    if not model_volume:
        mounts.append((models, "/models"))
    if confidence:
        mounts.append((Path(confidence).resolve(strict=True), "/confidence.json"))
    run = run_container(
        image,
        mounts,
        json.dumps(
            {
                "gpu": gpu,
                "reread": reread,
                "confidence": bool(confidence),
                "domain": domain,
                "runtime_image": image,
            }
        ),
        out / "worker",
        memory="10g",
        gpu=gpu,
        model_volume=model_volume,
    )
    result = {
        "status": run["status"],
        "data": {},
        "proposal_data": {},
        "fields": {},
        "payload": None,
        "issues": ["worker_did_not_complete"],
        "wall_seconds": run["seconds"],
    }
    if run["status"] == "completed":
        result = loads((out / "worker/stdout.json").read_bytes())
    result["run"] = run
    result["wall_seconds"] = run["seconds"]
    (out / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("schema", type=Path)
    parser.add_argument("--models", type=Path, default=Path("models/spike3"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--reread", action="store_true")
    parser.add_argument("--model-volume", help="Preprovisioned local docjson-spike3-* volume")
    parser.add_argument("--confidence-artifact", type=Path)
    parser.add_argument(
        "--confidence-domain", choices=["unknown", "fictional-v1"], default="unknown"
    )
    args = parser.parse_args()
    result = execute(
        args.pdf,
        args.schema,
        args.models,
        args.out,
        not args.cpu,
        args.reread,
        confidence=args.confidence_artifact,
        domain=args.confidence_domain,
        model_volume=args.model_volume,
    )
    print(f"{result['status']}: {args.out / 'result.json'} ({result['wall_seconds']:.1f}s)")
    if result["run"]["status"] != "completed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
