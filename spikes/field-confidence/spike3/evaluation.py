"""Evaluation-only label join: ground truth never enters workers or model features."""

from .legacy_metrics import equal, leaves


def labeled_rows(truth, result, group, identifier):
    expected = dict(leaves(truth))
    return [
        {
            "group": group,
            "document": identifier,
            "path": path,
            "features": dict(field["features"]),
            "grounded": field["status"] == "source_matched" if "status" in field else False,
            "correct": int(path in expected and equal(expected[path], field["value"])),
        }
        for path, field in result.get("fields", {}).items()
        if field["value"] is not None
    ]


def compare_corrections(truth, before, after):
    expected, old, new = (dict(leaves(x)) for x in (truth, before, after))
    counts = {"changed": 0, "fixed": 0, "regressed": 0, "still_wrong": 0}
    for path in old.keys() | new.keys():
        if equal(old.get(path), new.get(path)):
            continue
        counts["changed"] += 1
        was_correct = path in expected and equal(expected[path], old.get(path))
        now_correct = path in expected and equal(expected[path], new.get(path))
        counts[
            "fixed"
            if now_correct and not was_correct
            else "regressed"
            if was_correct and not now_correct
            else "still_wrong"
        ] += 1
    return counts


def aggregate(scores):
    counts = {
        key: sum(s[key] for s in scores)
        for key in (
            "expected_fields",
            "returned_fields",
            "correct_fields",
            "wrong_fields",
            "extra_fields",
        )
    }
    counts["precision"] = (
        counts["correct_fields"] / counts["returned_fields"] if counts["returned_fields"] else None
    )
    counts["recall"] = (
        counts["correct_fields"] / counts["expected_fields"] if counts["expected_fields"] else None
    )
    counts["exact_documents"] = sum(s["candidate_exact"] for s in scores)
    tables = [t for s in scores for t in s["tables"].values()]
    for key in ("expected_rows", "returned_rows", "correct_ordered_rows"):
        counts[key] = sum(t[key] for t in tables)
    counts["exact_tables"] = sum(t["exact"] for t in tables)
    counts["tables"] = len(tables)
    counts["documents"] = len(scores)
    return counts
