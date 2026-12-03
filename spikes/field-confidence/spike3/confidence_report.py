"""Fit on preassigned fictional groups, then evaluate held-out and public transfer rows."""

import argparse
import json
from pathlib import Path

from .confidence import fit_confidence, predict_confidence, report_scores
from .corpus import write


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
    args.out.mkdir(parents=True, exist_ok=False)
    write(args.out / "report.json", result)
    write(args.out / "confidence-artifact.json", result["artifact"])
    print(result["artifact"]["status"])
