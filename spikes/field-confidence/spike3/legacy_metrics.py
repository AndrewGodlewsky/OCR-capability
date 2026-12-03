"""Strict, source-independent benchmark scoring. Missing values never equal explicit nulls."""

import math
import statistics
from collections import Counter


def pointer(path, key):
    return path + "/" + str(key).replace("~", "~0").replace("/", "~1")


def leaves(value, path=""):
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from leaves(item, pointer(path, key))
    elif isinstance(value, list) and value:
        for index, item in enumerate(value):
            yield from leaves(item, pointer(path, index))
    else:
        yield path, value


def equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isfinite(a) and math.isfinite(b) and a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def arrays(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from arrays(item, pointer(path, key))
    elif isinstance(value, list):
        yield path, value


def score(truth, candidate, outcome):
    expected = dict(leaves(truth)) if truth else {}
    returned = dict(leaves(candidate)) if candidate else {}
    missing = sorted(set(expected) - set(returned))
    extra = sorted(set(returned) - set(expected))
    wrong = sorted(
        k for k in expected.keys() & returned.keys() if not equal(expected[k], returned[k])
    )
    correct = sorted(
        k for k in expected.keys() & returned.keys() if equal(expected[k], returned[k])
    )
    expected_tables, returned_tables = dict(arrays(truth)), dict(arrays(candidate))
    tables = {}
    for path, rows in expected_tables.items():
        actual = returned_tables.get(path, [])
        tables[path] = {
            "expected_rows": len(rows),
            "returned_rows": len(actual),
            "correct_ordered_rows": sum(equal(a, b) for a, b in zip(rows, actual)),
            "exact": path in returned_tables and equal(rows, actual),
        }
    scalar_expected = {
        k: v
        for k, v in expected.items()
        if not any(k == p or k.startswith(p + "/") for p in expected_tables)
    }
    scalar_correct = [k for k in correct if k in scalar_expected]
    scalar_returned = [
        k for k in returned if not any(k == p or k.startswith(p + "/") for p in expected_tables)
    ]
    return {
        "expected_fields": len(expected),
        "returned_fields": len(returned),
        "correct_fields": len(correct),
        "missing_fields": len(missing),
        "wrong_fields": len(wrong),
        "extra_fields": len(extra),
        "correct_paths": correct,
        "missing_paths": missing,
        "wrong_paths": wrong,
        "extra_paths": extra,
        "scalar_expected": len(scalar_expected),
        "scalar_correct": len(scalar_correct),
        "scalar_returned": len(scalar_returned),
        "candidate_exact": equal(truth, candidate),
        "false_acceptance": outcome.get("status") == "accepted"
        and not equal(truth, outcome.get("payload")),
        "tables": tables,
    }


def evidence_integrity(outcome):
    values = dict(leaves(outcome.get("candidate", {})))
    values = {k: v for k, v in values.items() if not isinstance(v, (list, dict))}
    evidence = outcome.get("evidence", {})
    pages = outcome.get("pages", [])
    missing, invalid = [], []
    for path in values:
        ev = evidence.get(path)
        if not ev:
            missing.append(path)
            continue
        page, start, end = ev.get("page"), ev.get("start"), ev.get("end")
        valid = type(page) is int and 1 <= page <= len(pages)
        if valid:
            text = pages[page - 1]["text"]
            valid = (
                type(start) is int
                and type(end) is int
                and 0 <= start < end <= len(text)
                and text[start:end] == ev.get("text")
            )
        if not valid:
            invalid.append(path)
    return {"checked_fields": len(values), "missing": missing, "invalid": invalid}


def summarize(reports):
    count = len(reports)
    totals = {
        k: sum(r.get(k, 0) for r in reports)
        for k in [
            "expected_fields",
            "returned_fields",
            "correct_fields",
            "missing_fields",
            "wrong_fields",
            "extra_fields",
            "scalar_expected",
            "scalar_correct",
            "scalar_returned",
        ]
    }
    states = dict(Counter(r["status"] for r in reports))
    times = sorted(r["wall_seconds"] for r in reports)
    all_tables = [t for r in reports for t in r["tables"].values()]
    return {
        "attempted": count,
        "statuses": states,
        **totals,
        "field_recall": totals["correct_fields"] / totals["expected_fields"]
        if totals["expected_fields"]
        else None,
        "field_precision": totals["correct_fields"] / totals["returned_fields"]
        if totals["returned_fields"]
        else None,
        "scalar_recall": totals["scalar_correct"] / totals["scalar_expected"]
        if totals["scalar_expected"]
        else None,
        "scalar_precision": totals["scalar_correct"] / totals["scalar_returned"]
        if totals["scalar_returned"]
        else None,
        "exact_candidates": sum(r["candidate_exact"] for r in reports),
        "automatic_coverage": states.get("accepted", 0) / count if count else None,
        "false_acceptances": sum(r["false_acceptance"] for r in reports),
        "table_count": len(all_tables),
        "exact_tables": sum(t["exact"] for t in all_tables),
        "expected_rows": sum(t["expected_rows"] for t in all_tables),
        "returned_rows": sum(t["returned_rows"] for t in all_tables),
        "correct_ordered_rows": sum(t["correct_ordered_rows"] for t in all_tables),
        "wall_seconds_median": statistics.median(times) if times else None,
        "wall_seconds_p95_observed": times[math.ceil(len(times) * 0.95) - 1] if times else None,
    }
