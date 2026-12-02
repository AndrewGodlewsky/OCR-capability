"""Replay observed public outputs through the new contract; not a new accuracy holdout."""

import argparse
import json
from pathlib import Path

from docjson.best_effort import assemble

from .catalogue import digest, extractor_digest, file_digest
from .metrics import equal, leaves


def threshold_summary(rows, threshold, unambiguous=False):
    selected = [
        r
        for r in rows
        if r["score"] is not None
        and r["score"] >= threshold
        and (not unambiguous or r["status"] == "found")
    ]
    correct = sum(r["correct"] for r in selected)
    return {
        "threshold": threshold,
        "require_unambiguous": unambiguous,
        "requested": len(rows),
        "selected": len(selected),
        "correct": correct,
        "wrong": len(selected) - correct,
        "coverage": len(selected) / len(rows) if rows else None,
        "precision": correct / len(selected) if selected else None,
    }


def replay(out):
    if out.exists():
        raise ValueError("Choose a new output file; retain previous experiments")
    manifests = [Path("bench/frozen.json"), Path("bench/variants-v2-frozen.json")]
    report_paths = [
        Path("docs/benchmarks/public-baseline.json"),
        Path("docs/benchmarks/variants-baseline.json"),
    ]
    cases, baselines, expected_ids = {}, {}, {}
    for path in manifests:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if digest(manifest["cases"]) != manifest["case_set_sha256"]:
            raise ValueError("Frozen inputs changed")
        expected_ids[manifest["case_set_sha256"]] = {c["id"] for c in manifest["cases"]}
        cases.update({c["id"]: c for c in manifest["cases"]})
    for path in report_paths:
        report = json.loads(path.read_text(encoding="utf-8"))
        if not report["complete"] or {c["id"] for c in report["cases"]} != expected_ids.get(
            report["case_set_sha256"]
        ):
            raise ValueError("Baseline report provenance mismatch")
        baselines.update({c["id"]: c for c in report["cases"]})
    model_path = Path("docs/benchmarks/model-comparison.json")
    model_report = json.loads(model_path.read_text(encoding="utf-8"))
    rows, case_reports, raw_inputs = [], [], []
    for item in model_report["cases"]:
        case = cases[item["id"]]
        raw_path, model_raw = Path(baselines[item["id"]]["raw_result"]), Path(item["raw_result"])
        prior = json.loads(raw_path.read_text(encoding="utf-8"))
        model = json.loads(model_raw.read_text(encoding="utf-8"))
        if (
            prior["metadata"]["document_sha256"] != case["sha256"]
            or prior["metadata"]["schema_sha256"] != case["schema_sha256"]
            or model.get("revision") != item["revision"]
        ):
            raise ValueError("Raw input provenance mismatch")
        raw_inputs.extend(
            [{"path": p.as_posix(), "sha256": file_digest(p)} for p in (raw_path, model_raw)]
        )
        result = assemble(prior, case["schema"], model)
        truth = dict(leaves(case["truth"]))
        scalar_paths = {f["path"] for f in item["fields"]}
        per_case = []
        for path in sorted(scalar_paths):
            field = result["fields"][path]
            per_case.append(
                {
                    "id": item["id"],
                    "path": path,
                    "score": field["confidence"]["score"],
                    "status": field["status"],
                    "correct": field["status"] != "missing" and equal(field["value"], truth[path]),
                    "alternatives": field["alternative_count"],
                }
            )
        rows.extend(per_case)
        case_reports.append(
            {
                "id": item["id"],
                "schema_valid": result["validation"]["valid"],
                "fields": per_case,
                "approved": False,
            }
        )
    report = {
        "experiment": "best-effort-v1 replay of previously observed outputs",
        "is_calibration": False,
        "new_model_inference": False,
        "proposal_threshold": 0.5,
        "saved_overlap_score_policy": "first",
        "replay_limits": "Saved outputs cannot recover higher overlap scores or conflicting label alternatives discarded by the old adapter; fresh best-effort jobs preserve them.",
        "projection_code_sha256": extractor_digest(),
        "inputs": [
            {"path": p.as_posix(), "sha256": file_digest(p)}
            for p in manifests + report_paths + [model_path]
        ],
        "raw_inputs": raw_inputs,
        "scalar_fields": len(rows),
        "approved_documents": 0,
        "thresholds": [
            threshold_summary(rows, t, u)
            for u in (False, True)
            for t in (0, 0.5, 0.8, 0.9, 0.95, 0.99)
        ],
        "cases": case_reports,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("scalar_fields", "thresholds")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    replay(parser.parse_args().out)
