from spike3.evaluation import compare_corrections, labeled_rows


def test_extra_predictions_are_wrong_and_absent_predictions_are_not_training_rows():
    result = {
        "fields": {
            "/id": {"value": "A", "features": {"length": 0.01}},
            "/extra": {"value": "X", "features": {}},
            "/absent": {"value": None, "features": {}},
        }
    }
    rows = labeled_rows({"id": "A"}, result, "g", "doc")
    assert [r["correct"] for r in rows] == [1, 0]
    assert all("id" not in r["features"] and "correct" not in r["features"] for r in rows)


def test_corrections_count_improvements_and_regressions_separately():
    result = compare_corrections({"a": 1, "b": 2}, {"a": 0, "b": 2}, {"a": 1, "b": 3})
    assert result == {"changed": 2, "fixed": 1, "regressed": 1, "still_wrong": 0}
