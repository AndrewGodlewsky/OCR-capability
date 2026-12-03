import math

import pytest

from spike3.confidence import fit_confidence, predict_confidence, report_scores
from spike3.verification import FEATURES


def rows(prefix, count=60):
    return [
        {
            "group": prefix + str(i % 3),
            "correct": i % 2,
            "features": {
                name: float(i % 2) if name == "native_match" else 0.0 for name in FEATURES
            },
        }
        for i in range(count)
    ]


def test_disjoint_training_and_calibration_required():
    with pytest.raises(ValueError):
        fit_confidence(rows("same"), rows("same"), "frozen-v1")


def test_one_class_does_not_become_confident_classifier():
    training = rows("train")
    for row in training:
        row["correct"] = 1
    assert fit_confidence(training, rows("cal"), "frozen-v1")["status"] == "unavailable"


def test_calibration_is_serializable_and_scope_is_explicit():
    artifact = fit_confidence(rows("train"), rows("cal"), "frozen-v1")
    good = rows("new")[1]["features"]
    bad = rows("new")[0]["features"]
    assert artifact["status"] == "experimental"
    assert predict_confidence(artifact, good, "frozen-v1", "fictional-v1") > predict_confidence(
        artifact, bad, "frozen-v1", "fictional-v1"
    )
    assert predict_confidence(artifact, good, "changed", "fictional-v1") is None
    assert predict_confidence(artifact, good, "frozen-v1", "public") is None
    with pytest.raises(ValueError):
        predict_confidence(artifact, {**good, FEATURES[0]: math.nan}, "frozen-v1", "fictional-v1")


def test_reporting_undefined_precision_and_calibration_errors():
    result = report_scores([0, 1], [0.1, 0.8], thresholds=[0.9, 0.5])
    assert result["thresholds"][0]["precision"] is None
    assert result["thresholds"][1]["precision"] == 1
    assert result["brier"] == pytest.approx(0.025)


def test_artifact_coefficients_are_validated_and_runtime_probability_stays_unvalidated():
    from spike3.confidence import attach_confidence
    from spike3.verification import FEATURES

    artifact = {
        "status": "experimental",
        "signature": "s",
        "domain": "fictional-v1",
        "features": FEATURES,
        "coefficient": [0] * len(FEATURES),
        "intercept": 0,
        "calibration_coefficient": 1,
        "calibration_intercept": 0,
    }
    fields = {"/a": {"value": "A", "features": {}, "probability": None}}
    attach_confidence(fields, artifact, "s", "fictional-v1")
    assert fields["/a"]["experimental_probability"] == 0.5
    assert fields["/a"]["probability"] is None
    artifact["coefficient"] = [0]
    with pytest.raises(ValueError, match="coefficients"):
        attach_confidence(fields, artifact, "s", "fictional-v1")
