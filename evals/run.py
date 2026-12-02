"""Measure synthetic correctness independently of tests; exit nonzero on false acceptance."""

import argparse
import json
import platform
import statistics
from pathlib import Path

from docjson.worker import run_isolated


def leaves(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from leaves(item, path + "/" + key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from leaves(item, path + "/" + str(index))
    else:
        yield path, value


def evaluate(root=Path("examples")):
    results = []
    for case in json.loads((root / "manifest.json").read_text()):
        schema = json.loads((root / case["schema"]).read_text())
        truth = json.loads((root / case["truth"]).read_text())
        outcome = run_isolated(root / case["pdf"], schema)
        expected = dict(leaves(truth))
        candidate = dict(leaves(outcome["candidate"]))
        match = outcome["payload"] == truth
        results.append(
            {
                "document": case["pdf"],
                "variant": case["variant"],
                "status": outcome["status"],
                "exact_payload_match": match,
                "exact_candidate_match": outcome["candidate"] == truth,
                "correct_candidate_fields": sum(candidate.get(k) == v for k, v in expected.items()),
                "expected_fields": len(expected),
                "candidate_fields": len(candidate),
                "seconds": outcome["metadata"]["seconds"],
                "issues": outcome["issues"],
            }
        )
    accepted = [r for r in results if r["status"] == "accepted"]
    return {
        "scope": "Development-only synthetic corpus; templates are not held out. Not a production accuracy estimate.",
        "runtime": platform.platform(),
        "python": platform.python_version(),
        "documents": len(results),
        "accepted": len(accepted),
        "exact_payload_matches": sum(r["exact_payload_match"] for r in results),
        "exact_candidate_matches": sum(r["exact_candidate_match"] for r in results),
        "false_acceptances": sum(not r["exact_payload_match"] for r in accepted),
        "median_pipeline_seconds": statistics.median(r["seconds"] for r in results),
        "cases": results,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("artifacts/evaluation.json"))
    args = parser.parse_args()
    report = evaluate()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "cases"}, indent=2))
    raise SystemExit(1 if report["false_acceptances"] else 0)


if __name__ == "__main__":
    main()
