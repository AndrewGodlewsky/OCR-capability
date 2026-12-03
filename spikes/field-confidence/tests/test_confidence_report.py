import pytest

from spike3.confidence_report import fit_and_report


def test_test_group_overlap_is_rejected_before_fit():
    rows = [
        {"set": split, "group": "same", "correct": 1, "features": {}}
        for split in ("train", "calibration", "test")
    ]
    with pytest.raises(ValueError, match="group leakage"):
        fit_and_report(rows, [], "sig")


def test_unavailable_fit_does_not_make_up_test_probabilities():
    rows = [
        {"set": split, "group": split, "correct": 1, "features": {}}
        for split in ("train", "calibration", "test")
    ]
    result = fit_and_report(rows, [], "sig")
    assert result["artifact"]["status"] == "unavailable"
    assert result["synthetic_test"] is None
    assert result["public_transfer"] is None


def test_filtered_extraction_keeps_failed_documents_and_separate_cohorts():
    from spike3.confidence_report import filtered_extraction

    report = {
        "cases": [
            {"id": "a", "set": "originals", "grounded_candidate": {"x": 1}},
            {"id": "b", "set": "originals", "grounded_candidate": {}},
            {"id": "c", "set": "variants", "grounded_candidate": {"x": 3}},
        ]
    }
    truths = {"a": {"x": 1}, "b": {"x": 2}, "c": {"x": 4}}
    scored = [
        {"document": "a", "path": "/x", "experimental_probability": 0.98},
        {"document": "c", "path": "/x", "experimental_probability": 0.3},
    ]
    result = filtered_extraction(report, truths, scored, 0.9)
    assert result["summary"]["originals"]["expected_fields"] == 2
    assert result["summary"]["originals"]["correct_fields"] == 1
    assert result["summary"]["originals"]["documents"] == 2
    assert result["summary"]["variants"]["returned_fields"] == 0
    assert result["summary"]["variants"]["precision"] is None


def test_group_uncertainty_refuses_three_group_precision_claim():
    from spike3.confidence_report import group_uncertainty

    rows = [{"group": str(i), "correct": 1, "experimental_probability": 0.95} for i in range(3)]
    result = group_uncertainty(rows)
    assert result["intervals"] is None
    assert result["groups"] == 3
