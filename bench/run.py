"""Run every frozen case, retaining failures. Raw document text stays in ignored artifacts."""

import argparse
import json
import platform
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from docjson.worker import run_isolated

from .catalogue import digest, extractor_digest, validate_case
from .metrics import evidence_integrity, score, summarize


def run(manifest_path, out, timeout=300):
    if out.exists():
        raise ValueError("Report already exists; choose a new output path to retain prior evidence")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if digest(manifest["cases"]) != manifest["case_set_sha256"]:
        raise ValueError("Frozen catalogue has changed")
    if extractor_digest() != manifest["extractor_sha256"]:
        raise ValueError("Extractor differs from frozen baseline; version a new experiment")
    started_at = datetime.now(timezone.utc).isoformat()
    run_id = uuid.uuid4().hex
    reports = []
    raw_dir = Path("artifacts/benchmark/results") / run_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    for case in manifest["cases"]:
        validate_case(case)
        if (
            digest(case["schema"]) != case["schema_sha256"]
            or digest(case["truth"]) != case["truth_sha256"]
        ):
            raise ValueError("Frozen schema/truth changed")
        start = time.perf_counter()
        error = None
        try:
            outcome = run_isolated(Path(case["file"]), case["schema"], timeout=timeout)
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
            outcome = {
                "status": "failed",
                "payload": None,
                "candidate": {},
                "issues": [],
                "pages": [],
            }
        wall = round(time.perf_counter() - start, 3)
        raw = raw_dir / (case["id"] + ".json")
        raw.write_text(json.dumps(outcome, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        report = {
            "id": case["id"],
            "publisher": case["publisher"],
            "family": case["family"],
            "complexity": case["complexity"],
            "features": case["features"],
            "cohort": case["cohort"],
            "variant": case["variant"],
            "source_group": case["source_group"],
            "status": outcome["status"],
            "wall_seconds": wall,
            "pipeline_seconds": outcome.get("metadata", {}).get("seconds"),
            "page_engines": dict(Counter(p["engine"] for p in outcome["pages"])),
            "error": error,
            "issue_codes": dict(Counter(i["code"] for i in outcome["issues"])),
            "evidence_integrity": evidence_integrity(outcome),
            "raw_result": raw.as_posix(),
            **score(case["truth"], outcome["candidate"], outcome),
        }
        reports.append(report)
        print(
            f"{case['id']}: {report['status']} {report['correct_fields']}/{report['expected_fields']} fields, {wall}s",
            flush=True,
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        # Checkpoint progress to keep interrupted/long packet runs inspectable.
        out.write_text(json.dumps({"complete": False, "cases": reports}, indent=2) + "\n")
    groups = {}
    for dimension in ["cohort", "family", "complexity", "variant", "publisher"]:
        groups[dimension] = {
            value: summarize([r for r in reports if r[dimension] == value])
            for value in sorted({r[dimension] for r in reports})
        }
    groups["features"] = {
        f: summarize([r for r in reports if f in r["features"]])
        for f in sorted({f for r in reports for f in r["features"]})
    }
    final = {
        "complete": True,
        "started_at": started_at,
        "run_id": run_id,
        "extractor_sha256": manifest["extractor_sha256"],
        "manifest": manifest_path.as_posix(),
        "case_set_sha256": manifest["case_set_sha256"],
        "baseline_commit": manifest["baseline_commit"],
        "runtime": platform.platform(),
        "python": platform.python_version(),
        "timeout_seconds": timeout,
        "summary": summarize(reports),
        "groups": groups,
        "cases": reports,
    }
    out.write_text(json.dumps(final, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(final["summary"], indent=2))
    return final


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("bench/frozen.json"))
    parser.add_argument("--out", type=Path, default=Path("artifacts/benchmark/report.json"))
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    result = run(args.manifest, args.out, args.timeout)
    raise SystemExit(1 if result["summary"]["false_acceptances"] else 0)
