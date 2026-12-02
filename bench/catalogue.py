"""Freeze annotated source inputs, not predictions. File bytes are checked on every run."""

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from docjson.schema import compile_schema

from .metrics import leaves


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()
    ).hexdigest()


def file_digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def extractor_digest(root=Path(".")):
    project = root / "spikes/baseline"
    if not project.is_dir():
        project = root  # Containers retain the original /app/src layout.
    source = project / "src/docjson"
    if not (source / "__init__.py").is_file() and not any(source.glob("*.py")):
        raise ValueError("Extractor source tree is missing or empty")
    return digest(
        {
            p.relative_to(project).as_posix(): file_digest(p)
            for p in sorted(source.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts
        }
    )


def validate_case(case, root=Path(".")):
    path = root / case["file"]
    if file_digest(path) != case["sha256"]:
        raise ValueError(f"{case['id']}: source hash mismatch")
    compile_schema(case["schema"])
    Draft202012Validator(case["schema"], format_checker=FormatChecker()).validate(case["truth"])
    expected = {p for p, v in leaves(case["truth"]) if not isinstance(v, (list, dict))}
    evidence = {e["path"] for e in case["evidence"]}
    if expected != evidence:
        raise ValueError(f"{case['id']}: incomplete evidence coverage: {expected ^ evidence}")
    for entry in case["evidence"]:
        if not 1 <= entry["page"] <= case.get("pages", 10000) or not entry["quote"]:
            raise ValueError(f"{case['id']}: invalid evidence page/quote")


def cohort(case):
    features = set(case["features"])
    if features & {"instructional_packet", "mixed_document_types", "forty_six_page_packet"}:
        return "packet_stress"
    if features & {
        "instructional_callouts",
        "annotated_infographic",
        "infographic",
        "two_invoice_images_on_one_page",
        "duplicate_invoice_panels",
    }:
        return "annotated_example"
    return "standalone"


def freeze(root=Path("."), destination=Path("bench/frozen.json")):
    if destination.exists():
        raise ValueError(
            "Frozen manifest already exists; use a new version/path instead of overwriting"
        )
    cases, seen = [], set()
    for source in sorted((root / "bench/cases").glob("*.json")):
        for case in json.loads(source.read_text(encoding="utf-8-sig")):
            if case.get("annotation_status") != "independently_reviewed_adjudicated":
                raise ValueError(f"{case['id']}: second annotation review required")
            validate_case(case, root)
            if case["id"] in seen:
                raise ValueError(f"Duplicate id: {case['id']}")
            seen.add(case["id"])
            case["schema_sha256"] = digest(case["schema"])
            case["truth_sha256"] = digest(case["truth"])
            case["source_group"] = case["sha256"]
            case["cohort"] = cohort(case)
            case["variant"] = "original"
            cases.append(case)
    if len({c["sha256"] for c in cases}) != len(cases):
        raise ValueError("Duplicate source bytes: do not count the same PDF twice")
    report = {
        "version": 1,
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "baseline_commit": "a9b5ee1a68ee07d23d756193c36605b83b0fde85",
        "working_head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "extractor_sha256": extractor_digest(root),
        "cases": cases,
        "case_set_sha256": digest(cases),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(
        f"Frozen {len(cases)} original PDFs from {len({c['publisher'] for c in cases})} publishers: {report['case_set_sha256']}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("bench/frozen.json"))
    args = parser.parse_args()
    freeze(destination=args.out)
