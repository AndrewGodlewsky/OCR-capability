import pytest


def test_missing_null_is_not_a_correct_field():
    from bench.metrics import score

    result = score({"optional": None}, {}, {"status": "needs_review", "payload": None})
    assert result["correct_fields"] == 0
    assert result["missing_fields"] == 1
    assert result["candidate_exact"] is False


def test_strict_types_extras_and_numeric_equivalence():
    from bench.metrics import score

    result = score(
        {"quantity": 1, "flag": False, "code": "001"},
        {"quantity": 1.0, "flag": 0, "code": "1", "extra": "x"},
        {"status": "accepted", "payload": {"quantity": 1.0, "flag": 0, "code": "1", "extra": "x"}},
    )
    assert result["correct_fields"] == 1
    assert result["wrong_fields"] == 2
    assert result["extra_fields"] == 1
    assert result["false_acceptance"] is True


def test_repeated_rows_are_ordered_and_missing_rows_count():
    from bench.metrics import score

    truth = {"items": [{"sku": "A", "qty": 1}, {"sku": "A", "qty": 2}]}
    candidate = {"items": [{"sku": "A", "qty": 2}]}
    result = score(truth, candidate, {"status": "needs_review", "payload": None})
    assert result["correct_fields"] == 1
    assert result["missing_fields"] == 2
    assert result["tables"]["/items"]["expected_rows"] == 2
    assert result["tables"]["/items"]["correct_ordered_rows"] == 0


def test_empty_array_and_escaped_property_names_are_scored():
    from bench.metrics import score

    result = score(
        {"a/b": {"~key": "v"}, "items": []},
        {"a/b": {"~key": "v"}},
        {"status": "needs_review", "payload": None},
    )
    assert result["missing_paths"] == ["/items"]
    assert result["correct_fields"] == 1
    assert result["candidate_exact"] is False


def test_one_wrong_accepted_payload_cannot_hide_behind_correct_candidate():
    from bench.metrics import score

    result = score({"id": "A"}, {"id": "A"}, {"status": "accepted", "payload": {"id": "B"}})
    assert result["candidate_exact"] is True
    assert result["false_acceptance"] is True


def test_evidence_integrity_checks_source_and_coverage():
    from bench.metrics import evidence_integrity

    outcome = {
        "candidate": {"id": "A", "number": 2},
        "pages": [{"text": "ID A"}],
        "evidence": {"/id": {"page": 1, "start": 3, "end": 4, "text": "FAKE"}},
    }
    result = evidence_integrity(outcome)
    assert result["missing"] == ["/number"]
    assert result["invalid"] == ["/id"]


def test_freeze_rejects_modified_pdf_and_invalid_truth(tmp_path):
    from bench.catalogue import validate_case

    case = {
        "id": "test",
        "file": str(tmp_path / "test.pdf"),
        "sha256": "wrong",
        "source_url": "https://example.com/source.pdf",
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
        "truth": {"id": "A"},
        "evidence": [{"path": "/id", "page": 1, "quote": "A"}],
    }
    (tmp_path / "test.pdf").write_bytes(b"%PDF-test")
    with pytest.raises(ValueError, match="hash"):
        validate_case(case, tmp_path)


def test_failure_retained_in_aggregate_denominators():
    from bench.metrics import summarize

    reports = [
        {
            "id": "a",
            "status": "failed",
            "expected_fields": 5,
            "correct_fields": 0,
            "returned_fields": 0,
            "missing_fields": 5,
            "wrong_fields": 0,
            "extra_fields": 0,
            "candidate_exact": False,
            "false_acceptance": False,
            "wall_seconds": 3,
            "tables": {},
        },
        {
            "id": "b",
            "status": "accepted",
            "expected_fields": 5,
            "correct_fields": 5,
            "returned_fields": 5,
            "missing_fields": 0,
            "wrong_fields": 0,
            "extra_fields": 0,
            "candidate_exact": True,
            "false_acceptance": False,
            "wall_seconds": 1,
            "tables": {},
        },
    ]
    summary = summarize(reports)
    assert summary["attempted"] == 2
    assert summary["field_recall"] == 0.5
    assert summary["automatic_coverage"] == 0.5
