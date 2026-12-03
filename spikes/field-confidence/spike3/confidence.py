"""Small local correctness estimator; synthetic calibration is explicitly experimental."""

import math

import numpy as np
from sklearn.linear_model import LogisticRegression

from .verification import FEATURES


def vector(features):
    values = [features.get(name, 0.0) for name in FEATURES]
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
        raise ValueError("finite numeric features required")
    return values


def sigmoid(value):
    return 1 / (1 + math.exp(-max(-700, min(700, value))))


def fit_confidence(training, calibration, signature):
    train_groups = {r["group"] for r in training}
    cal_groups = {r["group"] for r in calibration}
    if train_groups & cal_groups:
        raise ValueError("training/calibration group leakage")
    artifact = {
        "version": 1,
        "status": "unavailable",
        "signature": signature,
        "domain": "fictional-v1",
        "features": FEATURES,
        "train_groups": sorted(train_groups),
        "calibration_groups": sorted(cal_groups),
        "training_rows": len(training),
        "calibration_rows": len(calibration),
        "production_validated": False,
    }
    for name, rows in (("training", training), ("calibration", calibration)):
        labels = [r["correct"] for r in rows]
        if any(type(label) is not int or label not in (0, 1) for label in labels):
            raise ValueError("binary adjudicated labels required")
        if (
            len(rows) < 40
            or len({r["group"] for r in rows}) < 2
            or min(labels.count(0), labels.count(1)) < 5
        ):
            artifact["reason"] = (
                name + " needs >=40 fields, >=2 groups and >=5 outcomes of each class"
            )
            return artifact
    x = np.array([vector(r["features"]) for r in training])
    y = np.array([r["correct"] for r in training])
    model = LogisticRegression(C=1, max_iter=1000, random_state=42).fit(x, y)
    xcal = np.array([vector(r["features"]) for r in calibration])
    # The sigmoid is fitted only on independent calibration groups, not training scores.
    calibrator = LogisticRegression(C=1, max_iter=1000, random_state=42).fit(
        model.decision_function(xcal).reshape(-1, 1), [r["correct"] for r in calibration]
    )
    artifact.update(
        status="experimental",
        coefficient=model.coef_[0].tolist(),
        intercept=float(model.intercept_[0]),
        calibration_coefficient=float(calibrator.coef_[0, 0]),
        calibration_intercept=float(calibrator.intercept_[0]),
    )
    scores = [
        predict_confidence(artifact, r["features"], signature, "fictional-v1") for r in calibration
    ]
    policies = {}
    for target in (0.9, 0.95, 0.99):
        choices = []
        for threshold in sorted(set(scores)):
            labels = [r["correct"] for r, score in zip(calibration, scores) if score >= threshold]
            if len(labels) >= 20 and sum(labels) / len(labels) >= target:
                choices.append((len(labels), threshold))
        policies[str(target)] = max(choices)[1] if choices else None
    artifact["calibration_selected_thresholds"] = policies
    artifact["threshold_scope"] = "empirical calibration selection, not a guaranteed error bound"
    return artifact


def predict_confidence(artifact, features, signature, domain, *, transfer=False):
    if artifact["status"] != "experimental" or artifact["signature"] != signature:
        return None
    if artifact["domain"] != domain and not transfer:
        return None
    if artifact["features"] != FEATURES:
        raise ValueError("confidence feature version mismatch")
    numbers = artifact["coefficient"] + [
        artifact["intercept"],
        artifact["calibration_coefficient"],
        artifact["calibration_intercept"],
    ]
    if len(artifact["coefficient"]) != len(FEATURES) or any(
        type(v) not in (int, float) or not math.isfinite(v) for v in numbers
    ):
        raise ValueError("invalid confidence coefficients")
    raw = (
        sum(a * b for a, b in zip(vector(features), artifact["coefficient"]))
        + artifact["intercept"]
    )
    return sigmoid(artifact["calibration_coefficient"] * raw + artifact["calibration_intercept"])


def attach_confidence(fields, artifact, signature, domain):
    for field in fields.values():
        score = (
            predict_confidence(artifact, field["features"], signature, domain)
            if field["value"] is not None
            else None
        )
        field["probability"] = None
        field["experimental_probability"] = score
        field["confidence_status"] = (
            "synthetic_experiment_only"
            if score is not None
            else "unavailable_for_this_configuration_or_domain"
        )


def report_scores(labels, scores, thresholds=(0.5, 0.75, 0.9, 0.95, 0.99)):
    if len(labels) != len(scores):
        raise ValueError("unaligned evaluation rows")
    if any(label not in (0, 1) for label in labels) or any(
        not math.isfinite(s) or not 0 <= s <= 1 for s in scores
    ):
        raise ValueError("invalid evaluation labels/scores")
    bins = []
    for i in range(10):
        members = [(y, p) for y, p in zip(labels, scores) if min(9, int(p * 10)) == i]
        bins.append(
            {
                "lower": i / 10,
                "upper": (i + 1) / 10,
                "count": len(members),
                "mean_score": sum(p for _, p in members) / len(members) if members else None,
                "accuracy": sum(y for y, _ in members) / len(members) if members else None,
            }
        )
    result = {
        "fields": len(labels),
        "brier": sum((y - p) ** 2 for y, p in zip(labels, scores)) / len(labels)
        if labels
        else None,
        "reliability": bins,
        "thresholds": [],
    }
    for threshold in thresholds:
        retained = [y for y, p in zip(labels, scores) if p >= threshold]
        errors = labels.count(0)
        result["thresholds"].append(
            {
                "threshold": threshold,
                "retained": len(retained),
                "correct": sum(retained),
                "wrong": retained.count(0),
                "precision": sum(retained) / len(retained) if retained else None,
                "coverage_of_returned": len(retained) / len(labels) if labels else None,
                "errors_flagged_fraction": (errors - retained.count(0)) / errors
                if errors
                else None,
            }
        )
    return result
