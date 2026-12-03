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
