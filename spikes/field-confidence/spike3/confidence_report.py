"""Fit on preassigned fictional groups, then evaluate held-out and public transfer rows."""

import argparse
import json
import random
from copy import deepcopy
from pathlib import Path

from .comparison import score
from .confidence import fit_confidence, predict_confidence, report_scores
from .corpus import write
from .evaluation import aggregate
from .legacy_metrics import leaves
from .verification import set_value


def group_uncertainty(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["group"], []).append(row)
    result = {
        "groups": len(groups),
        "intervals": None,
        "scope": "500 group-bootstrap resamples of observed rows; descriptive, not a population or acceptance guarantee",
    }
    if len(groups) < 5:
        result["reason"] = "fewer than five document groups; no interval claim"
        return result
    rng = random.Random(42)
    samples = {"brier": [], "precision_at_0.95": []}
    values = list(groups.values())
    for _ in range(500):
        sample = [row for group in rng.choices(values, k=len(values)) for row in group]
        samples["brier"].append(
            sum((r["correct"] - r["experimental_probability"]) ** 2 for r in sample) / len(sample)
        )
        retained = [r["correct"] for r in sample if r["experimental_probability"] >= 0.95]
        if retained:
            samples["precision_at_0.95"].append(sum(retained) / len(retained))
    result["intervals"] = {
        key: {
            "lower": sorted(v)[int(0.025 * (len(v) - 1))],
            "upper": sorted(v)[int(0.975 * (len(v) - 1))],
            "defined_resamples": len(v),
        }
        if v
        else None
        for key, v in samples.items()
    }
    return result


def filtered_extraction(report, truths, scored, threshold):
    probabilities = {(r["document"], r["path"]): r["experimental_probability"] for r in scored}
    result = {
        "threshold": threshold,
        "cases": [],
        "summary": {},
        "scope": "evaluation-only synthetic-to-public transfer; every source benchmark case retained",
    }
    for case in report["cases"]:
        candidate = deepcopy(case["grounded_candidate"])
        for path, value in list(leaves(candidate)):
            if value is not None and not isinstance(value, (dict, list)):
                probability = probabilities.get((case["id"], path))
                if probability is None or probability < threshold:
                    set_value(candidate, path, None)
        result["cases"].append(
            {
                "id": case["id"],
                "set": case["set"],
                "candidate": candidate,
                "score": score(
                    truths[case["id"]], candidate, {"status": "review_required", "payload": None}
                ),
            }
        )
    for cohort in sorted({c["set"] for c in result["cases"]}):
        result["summary"][cohort] = aggregate(
            [c["score"] for c in result["cases"] if c["set"] == cohort]
        )
    return result


def fit_and_report(synthetic, public, signature):
    splits = {
        name: [r for r in synthetic if r["set"] == name]
        for name in ("train", "calibration", "test")
    }
    groups = {name: {r["group"] for r in rows} for name, rows in splits.items()}
    if any(
        groups[a] & groups[b]
        for a, b in (("train", "calibration"), ("train", "test"), ("calibration", "test"))
    ):
        raise ValueError("group leakage across confidence splits")
    artifact = fit_confidence(splits["train"], splits["calibration"], signature)
    result = {
        "artifact": artifact,
        "synthetic_test": None,
        "public_transfer": None,
        "production_validated": False,
        "note": "Synthetic test groups share a generator; public corpus is previously observed development data. Transfer scores are evaluation-only, not production probabilities.",
    }
    if artifact["status"] != "experimental":
        return result
    thresholds = sorted(
        set(
            [0.5, 0.75, 0.9, 0.95, 0.99]
            + [t for t in artifact["calibration_selected_thresholds"].values() if t is not None]
        )
    )
    for name, rows, transfer in (
        ("synthetic_test", splits["test"], False),
        ("public_transfer", public, True),
    ):
        scored = [
            {
                **r,
                "experimental_probability": predict_confidence(
                    artifact,
                    r["features"],
                    signature,
                    "public" if transfer else "fictional-v1",
                    transfer=transfer,
                ),
            }
            for r in rows
        ]
        result[name] = {
            "group_uncertainty": group_uncertainty(scored),
            "constant_calibration_prevalence_brier": report_scores(
                [r["correct"] for r in scored],
                [sum(r["correct"] for r in splits["calibration"]) / len(splits["calibration"])]
                * len(scored),
            )["brier"],
            "by_set": {
                cohort: report_scores(
                    [r["correct"] for r in scored if r["set"] == cohort],
                    [r["experimental_probability"] for r in scored if r["set"] == cohort],
                    thresholds,
                )
                for cohort in sorted({r["set"] for r in scored})
            },
            "all_proposals": report_scores(
                [r["correct"] for r in scored],
                [r["experimental_probability"] for r in scored],
                thresholds,
            ),
            "source_matched_only": report_scores(
                [r["correct"] for r in scored if r.get("grounded")],
                [r["experimental_probability"] for r in scored if r.get("grounded")],
                thresholds,
            ),
            "group_count": len({r["group"] for r in rows}),
            "document_count": len({r["document"] for r in rows}),
            "rows": scored,
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic", type=Path, required=True)
    parser.add_argument("--public", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    reports = [
        json.loads((p / "report.json").read_text(encoding="utf-8"))
        for p in (args.synthetic, args.public)
    ]
    if (
        any(not r["complete"] for r in reports)
        or reports[0]["signature"] != reports[1]["signature"]
    ):
        raise ValueError("complete, identically configured experiments required")
    rows = [
        json.loads((p / "field-rows.json").read_text(encoding="utf-8"))
        for p in (args.synthetic, args.public)
    ]
    result = fit_and_report(*rows, reports[0]["signature"])
    result["public_filtered_extraction"] = None
    if result["public_transfer"]:
        from .benchmark import load_public

        cases, _ = load_public(args.root)
        truths = {c["id"]: c["truth"] for c in cases}
        thresholds = [
            r["threshold"] for r in result["public_transfer"]["all_proposals"]["thresholds"]
        ]
        result["public_filtered_extraction"] = [
            filtered_extraction(reports[1], truths, result["public_transfer"]["rows"], t)
            for t in thresholds
        ]
    args.out.mkdir(parents=True, exist_ok=False)
    write(args.out / "report.json", result)
    write(args.out / "confidence-artifact.json", result["artifact"])
    print(result["artifact"]["status"])
