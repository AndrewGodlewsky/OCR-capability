"""Render auditable comparison tables from the completed frozen experiment report."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import mean


def percent(value):
    if value is None:
        return "not defined"
    return f"{100 * value:.1f}%"


def table(headers, rows):
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
        ]
        + ["| " + " | ".join(map(str, row)) + " |" for row in rows]
    )


def render(report):
    cases = report["cases"]
    assert report["complete"] and len(cases) == 34
    assert len({c["id"] for c in cases}) == 34
    assert Counter(c["set"] for c in cases) == {"originals": 24, "variants": 10}
    assert not any(c["evidence_check"]["invalid"] for c in cases)
    parts = [
        "# Full-schema comparison: measured tables",
        f"Experiment: `{report['experiment']}`. Scorer: `{report['scorer']}`. Generated from the complete JSON report; all 34 attempts count.",
        "Originals and correlated variants are reported separately. This corpus is previously observed development data. Grounded means source-backed; it does not establish the correct business role or calibrated confidence.",
    ]
    for group in ("originals", "variants"):
        summary = report["summary"][group]
        paired = [c for c in cases if c["set"] == group]
        wins = sum(
            c["grounded"]["correct_fields"] > c["baseline"]["correct_fields"] for c in paired
        )
        losses = sum(
            c["grounded"]["correct_fields"] < c["baseline"]["correct_fields"] for c in paired
        )
        rows = []
        for view, label in (
            ("baseline", "Historical baseline"),
            ("grounded", "New grounded candidate"),
            ("typed_proposals", "New typed proposals before evidence filtering"),
        ):
            s = summary[view]
            selected = [c[view] for c in cases if c["set"] == group]
            assert s["correct_fields"] == sum(c["correct_fields"] for c in selected)
            rows.append(
                [
                    label,
                    f"{s['correct_fields']}/{s['expected_fields']}",
                    percent(s["field_recall"]),
                    percent(s["field_precision"]),
                    s["returned_fields"],
                    s["wrong_fields"],
                    s["missing_fields"],
                    s["extra_fields"],
                    f"{s['correct_ordered_rows']}/{s['expected_rows']}",
                    f"{s['exact_tables']}/{s['table_count']}",
                    f"{s['exact_candidates']}/{s['attempted']}",
                ]
            )
        parts += [
            f"## {group.title()}",
            table(
                [
                    "View",
                    "Correct / requested",
                    "Recall",
                    "Precision",
                    "Returned",
                    "Wrong",
                    "Missing",
                    "Extra",
                    "Exact ordered rows",
                    "Exact tables",
                    "Exact documents",
                ],
                rows,
            ),
        ]
        parts += [
            "Typed proposals are normalized valid values with recognized physical row IDs, not raw model accuracy. Unknown/duplicate/malformed row proposals are counted below. Empty containers and nulls are not scalar predictions."
        ]
        parts += [
            f"By correct-value count per document, the new grounded path improves {wins}, regresses {losses}, and ties {len(paired) - wins - losses}. Aggregate field recall weights documents with more requested fields more heavily; mean per-document recall below gives each document equal weight."
        ]
        parts += [
            table(
                [
                    "View",
                    "Header values",
                    "Header precision",
                    "Mean per-document recall",
                    "Median seconds",
                    "Observed p95 seconds",
                ],
                [
                    [
                        label,
                        f"{summary[v]['scalar_correct']}/{summary[v]['scalar_expected']}",
                        percent(summary[v]["scalar_precision"]),
                        percent(
                            mean(
                                c[v]["correct_fields"] / c[v]["expected_fields"]
                                for c in cases
                                if c["set"] == group
                            )
                        ),
                        f"{summary[v]['wall_seconds_median']:.1f}",
                        f"{summary[v]['wall_seconds_p95_observed']:.1f}",
                    ]
                    for v, label in (
                        ("baseline", "Historical baseline"),
                        ("grounded", "New grounded candidate"),
                    )
                ],
            )
        ]
    originals = [c for c in cases if c["set"] == "originals"]
    for key in ("family", "cohort"):
        rows = []
        for value in sorted({c[key] for c in originals}):
            selected = [c for c in originals if c[key] == value]
            count = sum(c["grounded"]["expected_fields"] for c in selected)
            values = []
            for view in ("baseline", "grounded"):
                correct = sum(c[view]["correct_fields"] for c in selected)
                returned = sum(c[view]["returned_fields"] for c in selected)
                values += [
                    f"{correct}/{count} ({percent(correct / count)})",
                    percent(correct / returned) if returned else "no answers",
                ]
            rows.append([value, len(selected), *values])
        parts += [
            f"## Originals by {key}",
            table(
                [
                    key.title(),
                    "Documents",
                    "Baseline recall",
                    "Baseline precision",
                    "New recall",
                    "New precision",
                ],
                rows,
            ),
        ]
    parts += [
        "## All individual attempts",
        "All ordered-row counts use exact expected positions. A completed runtime can still return no useful answers.",
        table(
            [
                "Set / case",
                "Baseline correct",
                "New correct",
                "New wrong / extra",
                "New ordered rows",
                "Status",
                "Seconds",
            ],
            [
                [
                    f"{c['set']} / {c['id']}",
                    f"{c['baseline']['correct_fields']}/{c['baseline']['expected_fields']}",
                    f"{c['grounded']['correct_fields']}/{c['grounded']['expected_fields']}",
                    f"{c['grounded']['wrong_fields']} / {c['grounded']['extra_fields']}",
                    f"{sum(t['correct_ordered_rows'] for t in c['grounded']['tables'].values())}/{sum(t['expected_rows'] for t in c['grounded']['tables'].values())}",
                    c["grounded"]["status"],
                    f"{c['grounded']['wall_seconds']:.1f}",
                ]
                for c in cases
            ],
        ),
    ]
    statuses = Counter(c["grounded"]["status"] for c in cases)
    empty = [c["id"] for c in cases if not c["grounded"]["returned_fields"]]
    parts += [
        "## Failures, unresolved work and resource observations",
        table(["Runtime/result status", "Documents"], sorted(statuses.items())),
        f"Zero non-null grounded values: {len(empty)}/34. Cases: "
        + ", ".join(f"`{x}`" for x in empty)
        + ".",
    ]
    issues = Counter(issue for c in cases for issue in set(c["issues"]))
    parts += [
        table(
            ["Recorded issue (documents)", "Count"],
            sorted(issues.items(), key=lambda item: (-item[1], item[0])),
        )
    ]
    rejection = Counter()
    for c in cases:
        rejection.update(c["proposal_rejections"])
    parts += [table(["Typed row rejection", "Count"], sorted(rejection.items()))]
    resources = []
    for stage in ("parser", "semantic"):
        observed = [
            c[stage + "_measurement"]["cgroup_peak_bytes"]
            for c in cases
            if c.get(stage + "_measurement")
            and c[stage + "_measurement"].get("cgroup_peak_bytes") is not None
        ]
        resources.append(
            [
                stage,
                len(observed),
                f"{max(observed) / 1024**3:.3f}" if observed else "unknown",
            ]
        )
    parts += [
        table(
            [
                "Stage",
                "Cases with a reported peak",
                "Largest observed cgroup peak (GiB)",
            ],
            resources,
        ),
        f"Total new elapsed case time: {sum(c['grounded']['wall_seconds'] for c in cases) / 60:.1f} minutes. Model calls retained in completed-worker results: {sum(c['model_calls'] for c in cases)}; evaluated tokens: {sum(c['tokens_evaluated'] for c in cases)}; predicted tokens: {sum(c['tokens_predicted'] for c in cases)}. Killed jobs may have consumed unreported calls/tokens and peak memory; these are lower-bound observations, not complete metering.",
        "Containers run sequentially with four CPUs, 6 GiB memory/no swap and one 600-second document deadline. Cold startup is included. Historical baseline native-Windows timing is not a matched performance control. See the environment JSON for host/VM details.",
        "Source-span checks verify retained canonical evidence. They do not independently prove OCR correctness, field meaning, or complete tables. All approval payloads remain null; zero automatic acceptance is not proof of safe automation.",
    ]
    return "\n\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding="utf-8"))
    args.output.write_text(render(report), encoding="utf-8")


if __name__ == "__main__":
    main()
