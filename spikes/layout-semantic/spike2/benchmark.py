"""Run a separately versioned, offline comparison on the frozen 24 + 10 development cases."""

import argparse
import hashlib
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

from . import comparison, legacy_metrics
from .assets import digest, verify
from .cli import image_id, prepare_output
from .container_runtime import run_container
from .mapping import prepare


def canonical_digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()
    ).hexdigest()


def write(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )


def verify_image(image, expected, out):
    script = (
        "import json,hashlib; from pathlib import Path; "
        "paths=list(Path('spike2').rglob('*.py'))+[Path('uv.lock'),Path('trusted-assets.json')]; "
        "print(json.dumps({p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}))"
    )
    run = run_container(
        image, [], "", out, timeout=30, memory="4g", entrypoint="python", command=["-c", script]
    )
    if run["status"] != "completed":
        raise ValueError("image source inventory failed")
    actual = json.loads((out / "stdout.json").read_text(encoding="utf-8"))
    if actual != expected:
        raise ValueError(
            "image source inventory differs from benchmark source; rebuild both images"
        )
    return actual


def historical_outcome(root, item, archive):
    preserved = archive[item["id"]]
    raw_path = root / item["raw_result"]
    if raw_path.exists():
        if digest(raw_path) != preserved["raw_sha256"]:
            raise ValueError("historical raw observation changed")
        outcome = json.loads(raw_path.read_text(encoding="utf-8"))
        if any(outcome[k] != v for k, v in preserved["outcome"].items()):
            raise ValueError("historical candidate archive differs from original")
    return {**preserved, "report": item}


def load_cases(root):
    cases, historical, files = [], {}, {}
    for manifest_name, report_name in [
        ("frozen", "public-baseline"),
        ("variants-v2-frozen", "variants-baseline"),
    ]:
        manifest = root / f"bench/{manifest_name}.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if canonical_digest(data["cases"]) != data["case_set_sha256"]:
            raise ValueError("frozen case set changed")
        archived = root / "bench/baseline-observations-v1.json"
        archive = json.loads(archived.read_text(encoding="utf-8"))["cases"]
        files[str(archived.relative_to(root))] = digest(archived)
        files[str(manifest.relative_to(root))] = digest(manifest)
        report = root / f"docs/benchmarks/{report_name}.json"
        files[str(report.relative_to(root))] = digest(report)
        old = json.loads(report.read_text(encoding="utf-8"))
        if old["case_set_sha256"] != data["case_set_sha256"]:
            raise ValueError("historical report case mismatch")
        for item in old["cases"]:
            historical[item["id"]] = historical_outcome(root, item, archive)
        for case in data["cases"]:
            for key in ("schema", "truth"):
                if canonical_digest(case[key]) != case[key + "_sha256"]:
                    raise ValueError(f"changed {key}: {case['id']}")
            if digest(root / case["file"]) != case["sha256"]:
                raise ValueError(f"changed PDF: {case['id']}")
            prepare(case["schema"])
            original = historical[case["id"]]
            rescored = legacy_metrics.score(
                case["truth"], original["outcome"]["candidate"], original["outcome"]
            )
            for key in (
                "correct_fields",
                "returned_fields",
                "expected_fields",
                "tables",
                "candidate_exact",
            ):
                if rescored[key] != original["report"][key]:
                    raise ValueError(f"historical observation mismatch: {case['id']} {key}")
            cases.append({**case, "set": "originals" if manifest_name == "frozen" else "variants"})
    return cases, historical, files


def execute(case, root, models, images, out, memory):
    out.mkdir()
    started = time.monotonic()
    schema_path = out / "schema.json"
    write(schema_path, case["schema"])
    runs, result = {}, {"status": "failed", "data": {}, "proposal_data": {}, "payload": None}
    try:
        runs["parser"] = run_container(
            images["parser"],
            [(models, "/models"), (root / case["file"], "/input.pdf")],
            json.dumps({"provider": "docling", "input": "/input.pdf"}),
            out / "parser",
            timeout=600 - (time.monotonic() - started),
            memory=memory,
        )
        if runs["parser"]["status"] != "completed":
            result["status"] = runs["parser"]["status"]
        else:
            runs["semantic"] = run_container(
                images["semantic"],
                [
                    (models, "/models"),
                    (out / "parser/stdout.json", "/document.json"),
                    (schema_path, "/schema.json"),
                ],
                "",
                out / "semantic",
                timeout=600 - (time.monotonic() - started),
                memory=memory,
            )
            if runs["semantic"]["status"] == "completed":
                result = json.loads((out / "semantic/stdout.json").read_text(encoding="utf-8"))
            else:
                result["status"] = runs["semantic"]["status"]
    except Exception as exc:
        result["error_type"] = type(exc).__name__
        result["status"] = "timeout" if time.monotonic() - started >= 600 else "failed"
    result["runs"] = runs
    result["wall_seconds"] = time.monotonic() - started
    write(out / "result.json", result)
    return result


def report_case(case, result, historical, out):
    old = historical["outcome"]
    baseline = {
        **comparison.score(case["truth"], old["candidate"], old),
        "status": old["status"],
        "wall_seconds": historical["report"]["wall_seconds"],
    }
    current = {
        **comparison.score(case["truth"], result["data"], result),
        "status": result["status"],
        "wall_seconds": result["wall_seconds"],
    }
    raw = {
        **comparison.score(case["truth"], result["proposal_data"], result),
        "status": result["status"],
        "wall_seconds": result["wall_seconds"],
    }
    parser_file = out / "parser/stdout.json"
    parser = {}
    if parser_file.exists():
        try:
            parser = json.loads(parser_file.read_text(encoding="utf-8"))
        except ValueError:
            pass
    checked, invalid = 0, []
    page_text = {p["id"]: p["text"] for p in parser.get("pages", [])}
    for path, value in result.get("fields", {}).items():
        if value["value"] is None:
            continue
        checked += 1
        ev = value.get("evidence") or {}
        if page_text.get(ev.get("page"), "")[ev.get("start", 0) : ev.get("end", 0)] != ev.get(
            "text"
        ):
            invalid.append(path)
    return {
        "id": case["id"],
        "set": case["set"],
        "family": case["family"],
        "cohort": case["cohort"],
        "features": case["features"],
        "source_group": case["source_group"],
        "pdf_sha256": case["sha256"],
        "schema_sha256": case["schema_sha256"],
        "truth_sha256": case["truth_sha256"],
        "baseline_raw_sha256": historical["raw_sha256"],
        "baseline": baseline,
        "grounded": current,
        "typed_proposals": raw,
        "candidate": result["data"],
        "typed_candidate": result["proposal_data"],
        "proposal_rejections": result.get("proposal_rejections", {}),
        "baseline_candidate": old["candidate"],
        "issues": result.get("issues", []),
        "runs": result.get("runs", {}),
        "pages": result.get("pages", []),
        "row_coverage": result.get("row_coverage", {}),
        "parser_measurement": parser.get("measurement"),
        "semantic_measurement": result.get("measurement"),
        "model_calls": len(result.get("calls", [])),
        "tokens_evaluated": sum(
            c["response"].get("tokens_evaluated", 0) for c in result.get("calls", [])
        ),
        "tokens_predicted": sum(
            c["response"].get("tokens_predicted", 0) for c in result.get("calls", [])
        ),
        "evidence_check": {"checked": checked, "invalid": invalid},
        "result_sha256": digest(out / "result.json"),
    }


def summarize(cases):
    return {
        group: {
            view: legacy_metrics.summarize(
                [c[view] for c in cases if group == "all" or c["set"] == group]
            )
            for view in ("baseline", "grounded", "typed_proposals")
        }
        for group in ("originals", "variants", "all")
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--models", type=Path, default=Path("models/spike2"))
    parser.add_argument("--memory", choices=["4g", "6g", "16g"], default="6g")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    cases, historical, files = load_cases(root)
    models = args.models.resolve()
    manifest = root / "spikes/layout-semantic/trusted-assets.json"
    for provider in ("docling", "nuextract"):
        verify(manifest, models, provider)
    out = prepare_output(args.out)
    images = {
        key: image_id(tag)
        for key, tag in {
            "parser": "docjson-layout-docling:dev",
            "semantic": "docjson-layout-semantic:dev",
        }.items()
    }
    code = {
        str(p.relative_to(root)): digest(p)
        for p in sorted((root / "spikes/layout-semantic/spike2").rglob("*.py"))
    }
    for name in ("uv.lock", "Dockerfile", "trusted-assets.json"):
        p = root / "spikes/layout-semantic" / name
        code[str(p.relative_to(root))] = digest(p)
    owned = root / "spikes/layout-semantic"
    expected_image = {
        p.relative_to(owned).as_posix(): digest(p)
        for p in [
            *sorted((owned / "spike2").rglob("*.py")),
            owned / "uv.lock",
            owned / "trusted-assets.json",
        ]
    }
    verified_images = {
        key: verify_image(image, expected_image, out / (key + "-inventory"))
        for key, image in images.items()
    }
    report = {
        "experiment": "docling-nuextract-full-v1",
        "scorer": comparison.VERSION,
        "complete": False,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "provenance": {
            "frozen_files": files,
            "code": code,
            "images": images,
            "verified_image_sources": verified_images,
            "host": platform.platform(),
            "memory": args.memory,
            "cpus": 4,
            "deadline_seconds": 600,
            "maximum_calls": 16,
            "input_tokens": 6144,
            "output_tokens": 2048,
            "context_tokens": 8192,
            "timing_comparison": "Historical Windows baseline vs fresh Linux containers; not a controlled speed comparison",
            "corpus": "Previously observed development cases; not a holdout",
            "typed_proposals_scope": "Normalized valid scalar values and valid physical row IDs before evidence filtering; not raw model precision. Invalid/unknown/duplicate row proposals are counted separately; full raw responses retained in local case results.",
        },
        "cases": [],
    }
    write(out / "report.json", report)
    for index, case in enumerate(cases):
        print(f"[{index + 1}/{len(cases)}] {case['id']} starting", flush=True)
        result = execute(case, root, models, images, out / case["id"], args.memory)
        entry = report_case(case, result, historical[case["id"]], out / case["id"])
        report["cases"].append(entry)
        report["summary"] = summarize(report["cases"])
        write(out / "report.json", report)
        print(
            f"  {result['status']}: {entry['grounded']['correct_fields']}/{entry['grounded']['expected_fields']} fields; {result['wall_seconds']:.1f}s",
            flush=True,
        )
    report["complete"] = len(report["cases"]) == len(cases)
    report["finished_at"] = datetime.now(timezone.utc).isoformat()
    write(out / "report.json", report)


if __name__ == "__main__":
    main()
