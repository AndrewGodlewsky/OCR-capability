"""Run the first scalar-only PDF-to-JSON experiment in two offline containers."""

import argparse
import json
import subprocess
import time
from pathlib import Path

from .assets import verify
from .container_runtime import docker_environment, run_container
from .semantic import admit


def prepare_output(out: Path) -> Path:
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    return out


def image_id(tag):
    return subprocess.check_output(
        ["docker", "image", "inspect", tag, "--format", "{{.Id}}"],
        text=True,
        env=docker_environment(),
    ).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("schema", type=Path)
    parser.add_argument("--models", type=Path, default=Path("models/spike2"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--memory", choices=["4g", "6g", "16g"], default="6g")
    args = parser.parse_args()
    started = time.monotonic()
    manifest = Path(__file__).resolve().parents[1] / "trusted-assets.json"
    verify(manifest, args.models, "docling")
    verify(manifest, args.models, "nuextract")
    if args.schema.stat().st_size > 128 * 1024:
        raise ValueError("schema exceeds 128 KiB")
    admit(json.loads(args.schema.read_text(encoding="utf-8")))
    out = prepare_output(args.out)
    parse_run = run_container(
        image_id("docjson-layout-docling:dev"),
        [(args.models, "/models"), (args.pdf, "/input.pdf")],
        json.dumps({"provider": "docling", "input": "/input.pdf"}),
        out / "parser",
        memory=args.memory,
        timeout=600 - (time.monotonic() - started),
    )
    if parse_run["status"] != "completed":
        raise RuntimeError(f"parser {parse_run['status']}; observations retained in {out}")
    remaining = 600 - (time.monotonic() - started)
    if remaining <= 0:
        raise TimeoutError("document deadline expired after parsing")
    semantic_run = run_container(
        image_id("docjson-layout-semantic:dev"),
        [
            (args.models, "/models"),
            (out / "parser/stdout.json", "/document.json"),
            (args.schema, "/schema.json"),
        ],
        "",
        out / "semantic",
        memory=args.memory,
        timeout=remaining,
    )
    if semantic_run["status"] != "completed":
        raise RuntimeError(
            f"semantic stage {semantic_run['status']}; observations retained in {out}"
        )
    result = json.loads((out / "semantic/stdout.json").read_text(encoding="utf-8"))
    result["runs"] = {"parser": parse_run, "semantic": semantic_run}
    result["total_seconds"] = time.monotonic() - started
    (out / "result.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Review-required experimental result: {out / 'result.json'}")


if __name__ == "__main__":
    main()
