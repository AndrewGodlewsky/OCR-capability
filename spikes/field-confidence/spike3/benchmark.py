"""Frozen-corpus jobs with immutable source/image provenance and explicit failures."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

from . import comparison
from .cli import execute, image_id
from .container_runtime import run_container
from .contract import prepare
from .corpus import write
from .evaluation import aggregate, compare_corrections, labeled_rows
from .provenance import confidence_signature


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical_digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()
    ).hexdigest()


def verify_file(path, expected):
    if digest(path) != expected:
        raise ValueError(f"changed input: {path}")


def load_public(root):
    root = Path(root)
    cases, files = [], {}
    for name, cohort in (("frozen", "originals"), ("variants-v2-frozen", "variants")):
        path = root / f"bench/{name}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        if canonical_digest(data["cases"]) != data["case_set_sha256"]:
            raise ValueError("changed frozen case set")
        files[path.relative_to(root).as_posix()] = digest(path)
        for case in data["cases"]:
            for key in ("schema", "truth"):
                if canonical_digest(case[key]) != case[key + "_sha256"]:
                    raise ValueError("changed schema/truth")
            prepare(case["schema"])
            cases.append({**case, "set": cohort})
    return cases, files


def inventory(project):
    paths = list((project / "spike3").rglob("*.py")) + [
        project / "uv.lock",
        project / "trusted-assets.json",
    ]
    return {p.relative_to(project).as_posix(): digest(p) for p in paths}


def verify_image(image, expected, out):
    script = "import json,hashlib;from pathlib import Path;paths=list(Path('spike3').rglob('*.py'))+[Path('uv.lock'),Path('trusted-assets.json')];print(json.dumps({'sources':{p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'runtime':{n:hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in ['engine.sha256','ocr-assets.sha256','debian-packages.txt']}}))"
    run = run_container(
        image, [], "", out, timeout=30, memory="4g", entrypoint="python", command=["-c", script]
    )
    if run["status"] != "completed":
        raise ValueError("image source inventory failed")
    actual = json.loads((out / "stdout.json").read_text(encoding="utf-8"))
    if actual["sources"] != expected:
        raise ValueError("image/source mismatch; rebuild image")
    return actual["runtime"]


def run_benchmark(root, out, models, corpus=None, reread=False, gpu=True, model_volume=None):
    root, out, models = (Path(p).resolve() for p in (root, out, models))
    out.mkdir(parents=True, exist_ok=False)
    if corpus:
        corpus = Path(corpus).resolve()
        manifest = json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))
        cases = [{**c, "set": c["split"], "sha256": c["pdf_sha256"]} for c in manifest["cases"]]
        files = {"fictional-manifest": digest(corpus / "manifest.json")}
        input_root = corpus
    else:
        cases, files = load_public(root)
        input_root = root
    for case in cases:
        verify_file(input_root / case["file"], case["sha256"])
        if corpus:
            for key in ("truth", "schema"):
                path = corpus / case["id"] / (key + ".json")
                verify_file(path, case[key + "_sha256"])
                if json.loads(path.read_text(encoding="utf-8")) != case[key]:
                    raise ValueError("manifest and materialized labels differ")
    image = image_id("docjson-confidence:dev" if gpu else "docjson-confidence-cpu:dev")
    sources = inventory(root / "spikes/field-confidence")
    runtime = verify_image(image, sources, out / "inventory")
    provenance = {
        "runtime": runtime,
        "model_storage": "verified local Docker volume"
        if model_volume
        else "verified host bind mount",
        "image": image,
        "sources": sources,
        "inputs": files,
        "gpu": gpu,
        "reread": reread,
        "host": platform.platform(),
        "seconds_limit": 600,
        "cpus": 4,
        "memory_gib": 10,
        "model_assets": json.loads(
            (root / "spikes/field-confidence/trusted-assets.json").read_text()
        ),
    }
    signature = confidence_signature(
        sources, provenance["model_assets"], gpu, reread, image, runtime
    )
    report = {
        "experiment": "field-confidence-v1",
        "scorer": comparison.VERSION,
        "complete": False,
        "signature": signature,
        "provenance": provenance,
        "cases": [],
        "summary": {},
    }
    write(out / "report.json", report)
    rows = []
    for index, case in enumerate(cases):
        case_out = out / case["id"]
        case_out.mkdir()
        schema_path = case_out / "schema.json"
        write(schema_path, case["schema"])
        result = execute(
            input_root / case["file"],
            schema_path,
            models,
            case_out / "job",
            gpu,
            reread,
            image,
            model_volume=model_volume,
        )
        record = {
            "id": case["id"],
            "set": case["set"],
            "family": case["family"],
            "pdf_sha256": case["sha256"],
            "status": result["status"],
            "wall_seconds": result["wall_seconds"],
            "raw_sha256": digest(case_out / "job/result.json"),
            "proposal": comparison.score(case["truth"], result["proposal_data"], result),
            "grounded": comparison.score(case["truth"], result["data"], result),
            "page_coverage": result.get("page_coverage"),
            "measurement": result.get("measurement"),
            "candidate": result["proposal_data"],
            "grounded_candidate": result["data"],
            "corrections": compare_corrections(
                case["truth"],
                result.get("base", {}).get("proposal_data", {}),
                result["proposal_data"],
            )
            if reread
            else None,
            "rereads": len(result.get("rereads", [])),
        }
        rows.extend(
            {**r, "set": case["set"]}
            for r in labeled_rows(
                case["truth"],
                result,
                case.get("group", case.get("source_group", case["sha256"])),
                case["id"],
            )
        )
        report["cases"].append(record)
        for cohort in sorted({c["set"] for c in report["cases"]}):
            subset = [c for c in report["cases"] if c["set"] == cohort]
            report["summary"][cohort] = {
                arm: aggregate([c[arm] for c in subset]) for arm in ("proposal", "grounded")
            }
        write(out / "report.json", report)
        write(out / "field-rows.json", rows)
        print(
            f"{index + 1}/{len(cases)} {case['id']} {result['status']} {result['wall_seconds']:.1f}s",
            flush=True,
        )
    report["complete"] = True
    write(out / "report.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--models", type=Path, default=Path("models/spike3"))
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--reread", action="store_true")
    parser.add_argument("--model-volume")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    run_benchmark(
        args.root, args.out, args.models, args.corpus, args.reread, not args.cpu, args.model_volume
    )
