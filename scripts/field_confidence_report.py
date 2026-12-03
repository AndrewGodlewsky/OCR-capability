"""Render a management-readable comparison from immutable saved measurements."""

import hashlib
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL = "7b1bf127e649af6bd9b16d8167ff27e6144e580bd3c61ee325a63a1948d8c4cd"


def require_complete(report, count):
    if not report["complete"] or len(report["cases"]) != count:
        raise ValueError("complete expected case set required")


def row(name, values):
    correct, expected, returned = (
        values[k] for k in ("correct_fields", "expected_fields", "returned_fields")
    )
    precision = f"{correct / returned:.1%}" if returned else "undefined"
    return f"| {name} | {correct}/{expected} | {precision} ({returned} returned) | {values['correct_ordered_rows']}/{values['expected_rows']} | {values['exact_tables']}/{values.get('tables', values.get('table_count'))} | {values.get('exact_documents', values.get('exact_candidates'))}/{values.get('documents', values.get('attempted'))} |"


def main():
    directory = ROOT / "docs/benchmarks"
    historical_path = directory / "layout-semantic-v2.json"
    if hashlib.sha256(historical_path.read_bytes()).hexdigest() != HISTORICAL:
        raise ValueError("historical report changed")
    old = json.loads(historical_path.read_text(encoding="utf-8"))
    a, c, synthetic, confidence = [
        json.loads((directory / name).read_text(encoding="utf-8"))
        for name in (
            "field-confidence-v2-a.json",
            "field-confidence-v2-c.json",
            "field-confidence-v2-synthetic.json",
            "field-confidence-v2-calibration.json",
        )
    ]
    for report, count in ((old, 34), (a, 34), (c, 34), (synthetic, 48)):
        require_complete(report, count)
    if {x["id"] for x in a["cases"]} != {x["id"] for x in old["cases"]} or {
        x["id"] for x in c["cases"]
    } != {x["id"] for x in old["cases"]}:
        raise ValueError("case IDs differ")
    out = [
        "# Field-confidence spike: measured comparison",
        "",
        "Same frozen PDFs, schemas and labels; unchanged `nonnull-ordered-v1` scoring. Originals and correlated variants remain separate. Public documents are seen development data. No automatic approval is enabled.",
        "",
    ]
    for cohort in ("originals", "variants"):
        out += [
            f"## {cohort.title()}",
            "",
            "| Approach | Correct/requested values | Precision | Correct/expected rows | Exact tables | Exact documents |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for name, values in (
            ("Baseline grounded", old["summary"][cohort]["baseline"]),
            ("Layout-semantic grounded", old["summary"][cohort]["grounded"]),
            (
                "Layout-semantic typed proposals",
                old["summary"][cohort]["typed_proposals"],
            ),
            ("NuExtract3 proposals (A)", a["summary"][cohort]["proposal"]),
            ("NuExtract3 source-matched (A)", a["summary"][cohort]["grounded"]),
            ("Scalar reread proposals (C)", c["summary"][cohort]["proposal"]),
            ("Scalar reread source-matched (C)", c["summary"][cohort]["grounded"]),
        ):
            out.append(row(name, values))
        out.append("")
    out += [
        "## Confidence experiment (B)",
        "",
        f"Fit status: **{confidence['artifact']['status']}**. Training rows: {confidence['artifact']['training_rows']}; calibration rows: {confidence['artifact']['calibration_rows']}.",
        "",
    ]
    if confidence["artifact"]["status"] != "experimental":
        out += [
            confidence["artifact"]["reason"]
            + ". No fitted probability or filtered extraction result is claimed.",
            "",
        ]
    else:
        out += [
            "Experimental probabilities are calibrated on fictional groups only. Public transfer scores cannot be treated as validated production probabilities. The threshold tables describe observations, not achieved error guarantees.",
            "",
            "| Evaluation | Returned fields | Brier (lower is better) | Constant calibration-prevalence Brier | Groups |",
            "|---|---:|---:|---:|---:|",
        ]
        for name in ("synthetic_test", "public_transfer"):
            entry = confidence[name]
            out.append(
                f"| {name} | {entry['all_proposals']['fields']} | {entry['all_proposals']['brier']:.4f} | {entry['constant_calibration_prevalence_brier']:.4f} | {entry['group_count']} |"
            )
        out += [
            "",
            "The constant comparator uses calibration prevalence, never test labels. Reliability bins, threshold curves and descriptive group bootstrap intervals are in the JSON report. Three synthetic test groups do not support an interval claim.",
            "",
        ]
        for cohort in ("originals", "variants"):
            out += [
                f"### Confidence-filtered source-matched values: {cohort}",
                "",
                "| Threshold | Correct/requested values | Precision | Correct/expected rows | Exact tables | Exact documents |",
                "|---|---:|---:|---:|---:|---:|",
            ]
            for filtered in confidence["public_filtered_extraction"]:
                out.append(row(f"{filtered['threshold']:.6f}", filtered["summary"][cohort]))
            out.append("")
    out += ["## Re-reading and runtime", ""]
    corrections = {
        key: sum(case["corrections"][key] for case in c["cases"])
        for key in ("changed", "fixed", "regressed", "still_wrong")
    }
    out += [
        f"Scalar re-reading changed {corrections['changed']} proposals: {corrections['fixed']} fixed, {corrections['regressed']} regressed, {corrections['still_wrong']} changed without becoming correct. Disagreements stay withheld. Array fields are not reread.",
        "",
    ]
    for name, report in (("A", a), ("C", c)):
        times = [case["wall_seconds"] for case in report["cases"]]
        failures = [case["id"] for case in report["cases"] if case["status"] != "review_required"]
        out += [
            f"Arm {name}: median {statistics.median(times):.1f}s; slowest {max(times):.1f}s; failed/timeout cases: {', '.join(failures) or 'none'}. All 34 attempts remain in the denominators.",
            "",
        ]
    out += [
        "Profile: one RTX 5080, four CPU cores, 10 GiB container RAM, verified local Docker model volume, fresh worker per document, 600-second deadline. Historical CPU/native-Windows times are not a matched hardware comparison. GPU memory samples cover the whole visible device and may include other host workloads.",
        "",
        "## Per-document results",
        "",
        "| Document | A proposals correct/requested | A grounded correct | C proposals correct | A seconds | C seconds |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    by_id = {case["id"]: case for case in c["cases"]}
    for case in a["cases"]:
        other = by_id[case["id"]]
        out.append(
            f"| {case['id']} | {case['proposal']['correct_fields']}/{case['proposal']['expected_fields']} | {case['grounded']['correct_fields']} | {other['proposal']['correct_fields']} | {case['wall_seconds']:.1f} | {other['wall_seconds']:.1f} |"
        )
    out += [
        "",
        "Generated by `python scripts/field_confidence_report.py`. Full source/runtime/input identities and per-case metrics remain in the adjacent JSON reports. The pre-review v1 run is retained locally and is not mixed into these v2 measurements.",
        "",
    ]
    (directory / "field-confidence-v2-tables.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
