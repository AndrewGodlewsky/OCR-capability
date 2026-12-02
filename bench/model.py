"""Compare scalar suggestions on preregistered cases; no suggestions become payloads."""

import argparse
import json
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from docjson.extraction import normalize
from docjson.schema import kind, pointer

from .catalogue import digest, extractor_digest, file_digest
from .metrics import equal, leaves


def scalar_specs(schema, path=""):
    for key, spec in schema["properties"].items():
        child = pointer(path, key)
        if kind(spec) == "object":
            yield from scalar_specs(spec, child)
        elif kind(spec) != "array":
            yield child, spec


def score_suggestions(case, outcome):
    truth = dict(leaves(case["truth"]))
    rows = []
    for path, spec in scalar_specs(case["schema"]):
        values = sorted(
            [s for s in outcome.get("suggestions", []) if s["path"] == path],
            key=lambda s: -s["model_score"],
        )
        hits = []
        for suggestion in values:
            try:
                hits.append(equal(normalize(suggestion["text"], spec), truth[path]))
            except ValueError:
                hits.append(False)
        rows.append(
            {
                "path": path,
                "returned": bool(values),
                "top_correct": bool(hits and hits[0]),
                "any_correct": any(hits),
                "suggestions": len(values),
                "correct_suggestions": sum(hits),
            }
        )
    return {
        "expected": len(rows),
        "returned": sum(r["returned"] for r in rows),
        "top_correct": sum(r["top_correct"] for r in rows),
        "any_correct": sum(r["any_correct"] for r in rows),
        "suggestions": sum(r["suggestions"] for r in rows),
        "correct_suggestions": sum(r["correct_suggestions"] for r in rows),
        "fields": rows,
    }


def comparison_inputs(reports, manifests):
    cases, baselines = {}, {}
    manifest_ids = {}
    for path in manifests:
        data = json.loads(path.read_text(encoding="utf-8"))
        if (
            digest(data["cases"]) != data["case_set_sha256"]
            or extractor_digest() != data["extractor_sha256"]
        ):
            raise ValueError("Frozen inputs or extractor changed")
        identifiers = {c["id"] for c in data["cases"]}
        if len(identifiers) != len(data["cases"]) or identifiers & cases.keys():
            raise ValueError("Duplicate manifest case IDs")
        manifest_ids[data["case_set_sha256"]] = identifiers
        cases.update({c["id"]: c for c in data["cases"]})
    for path in reports:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not data["complete"] or data["extractor_sha256"] != extractor_digest():
            raise ValueError("Complete frozen-baseline reports required")
        identifiers = {c["id"] for c in data["cases"]}
        if identifiers != manifest_ids.get(data.get("case_set_sha256")):
            raise ValueError("Report does not match a supplied frozen catalogue")
        if len(identifiers) != len(data["cases"]) or identifiers & baselines.keys():
            raise ValueError("Duplicate baseline report case IDs")
        baselines.update({c["id"]: c for c in data["cases"]})
    return cases, baselines


def run(reports, manifests, subset_path, model_dir, out):
    if out.exists():
        raise ValueError("Report already exists; retain prior evidence")
    config = json.loads(subset_path.read_text(encoding="utf-8"))
    cases, baselines = comparison_inputs(reports, manifests)
    run_id = uuid.uuid4().hex
    folder = Path("artifacts/benchmark/model") / run_id
    folder.mkdir(parents=True)
    rows = []
    for identifier in config["cases"]:
        case, baseline = cases[identifier], baselines[identifier]
        raw_baseline = json.loads(Path(baseline["raw_result"]).read_text(encoding="utf-8"))
        metadata = raw_baseline.get("metadata", {})
        if (
            metadata.get("document_sha256") != case["sha256"]
            or metadata.get("schema_sha256") != case["schema_sha256"]
        ):
            raise ValueError(
                "Raw baseline source/schema provenance mismatch or recognition unavailable"
            )
        request = folder / (identifier + ".input.json")
        result = folder / (identifier + ".json")
        request.write_text(
            json.dumps({"pages": raw_baseline["pages"], "schema": case["schema"]}), encoding="utf-8"
        )
        start = time.perf_counter()
        error = None
        try:
            process = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "bench.model",
                    "--worker",
                    str(request),
                    "--model-dir",
                    str(model_dir),
                    "--out",
                    str(result),
                ],
                capture_output=True,
                timeout=config["timeout_seconds"],
            )
            if process.returncode:
                raise RuntimeError(process.stderr.decode("utf-8", errors="replace")[-2000:])
            outcome = json.loads(result.read_text(encoding="utf-8"))
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
            outcome = {"suggestions": [], "status": "failed"}
            result.write_text(json.dumps(outcome), encoding="utf-8")
        row = {
            "id": identifier,
            "source_group": case["source_group"],
            "wall_seconds": round(time.perf_counter() - start, 3),
            "error": error,
            "raw_result": result.as_posix(),
            "revision": outcome.get("revision"),
            "window_failures": len(outcome.get("window_failures", [])),
            "baseline_correct": baseline["scalar_correct"],
            "baseline_returned": baseline["scalar_returned"],
            **score_suggestions(case, outcome),
        }
        if row["expected"] != baseline["scalar_expected"]:
            raise ValueError("Scalar denominators differ")
        rows.append(row)
        print(
            f"{identifier}: model top {row['top_correct']}/{row['expected']}, any {row['any_correct']}; baseline {row['baseline_correct']}; {row['wall_seconds']}s",
            flush=True,
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"complete": False, "cases": rows}, indent=2), encoding="utf-8")
    totals = {
        k: sum(r[k] for r in rows)
        for k in [
            "expected",
            "returned",
            "top_correct",
            "any_correct",
            "suggestions",
            "correct_suggestions",
            "baseline_correct",
            "baseline_returned",
            "wall_seconds",
            "window_failures",
        ]
    }
    totals["failed_cases"] = sum(r["error"] is not None for r in rows)
    for name, numerator, denominator in [
        ("top_recall", "top_correct", "expected"),
        ("top_precision", "top_correct", "returned"),
        ("any_recall", "any_correct", "expected"),
        ("suggestion_precision", "correct_suggestions", "suggestions"),
        ("baseline_recall", "baseline_correct", "expected"),
        ("baseline_precision", "baseline_correct", "baseline_returned"),
    ]:
        totals[name] = totals[numerator] / totals[denominator] if totals[denominator] else None
    final = {
        "complete": True,
        "run_id": run_id,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "subset": config,
        "subset_sha256": digest(config),
        "inputs": [{"path": p.as_posix(), "sha256": file_digest(p)} for p in manifests + reports],
        "extractor_sha256": extractor_digest(),
        "device": "cpu",
        "threads": 2,
        "automatic_payloads": 0,
        "summary": totals,
        "cases": rows,
    }
    out.write_text(json.dumps(final, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", type=Path)
    parser.add_argument("--model-dir", type=Path, default=Path("models/gliner2-base-v1"))
    parser.add_argument("--reports", nargs="+", type=Path)
    parser.add_argument("--manifests", nargs="+", type=Path)
    parser.add_argument("--subset", type=Path, default=Path("bench/model-subset.json"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.worker:
        from docjson.gliner import suggest

        request = json.loads(args.worker.read_text(encoding="utf-8"))
        result = suggest(request["pages"], request["schema"], args.model_dir)
        args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    else:
        run(args.reports, args.manifests, args.subset, args.model_dir, args.out)
