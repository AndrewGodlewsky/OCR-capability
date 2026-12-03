"""Versioned common scoring: non-null scalar predictions, strict ordered rows."""

from . import legacy_metrics

VERSION = "nonnull-ordered-v1"


def score(truth, candidate, outcome):
    result = legacy_metrics.score(truth, candidate, outcome)
    expected = dict(legacy_metrics.leaves(truth))
    returned = {
        p: v
        for p, v in legacy_metrics.leaves(candidate)
        if v is not None and not isinstance(v, (dict, list))
    }
    expected = {p: v for p, v in expected.items() if not isinstance(v, (dict, list))}
    correct = sorted(
        p
        for p in expected.keys() & returned.keys()
        if legacy_metrics.equal(expected[p], returned[p])
    )
    wrong = sorted(expected.keys() & returned.keys() - set(correct))
    missing = sorted(expected.keys() - returned.keys())
    extra = sorted(returned.keys() - expected.keys())
    tables = dict(legacy_metrics.arrays(truth))

    def scalar(path):
        return not any(path.startswith(p + "/") for p in tables)

    result.update(
        expected_fields=len(expected),
        returned_fields=len(returned),
        correct_fields=len(correct),
        wrong_fields=len(wrong),
        missing_fields=len(missing),
        extra_fields=len(extra),
        correct_paths=correct,
        wrong_paths=wrong,
        missing_paths=missing,
        extra_paths=extra,
        scalar_expected=sum(scalar(p) for p in expected),
        scalar_returned=sum(scalar(p) for p in returned),
        scalar_correct=sum(scalar(p) for p in correct),
    )
    return result
