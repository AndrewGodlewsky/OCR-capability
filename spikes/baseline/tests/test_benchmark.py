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


def test_existing_report_is_never_overwritten(tmp_path):
    from bench.run import run

    report = tmp_path / "report.json"
    report.write_text("prior evidence")
    with pytest.raises(ValueError, match="already exists"):
        run(tmp_path / "unused.json", report)
    assert report.read_text() == "prior evidence"


def test_variant_rejects_mutated_catalogue_before_writing_assets(tmp_path, monkeypatch):
    import json

    from bench.variants import create

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "source.json"
    source.write_text(json.dumps({"cases": [], "case_set_sha256": "wrong"}))
    with pytest.raises(ValueError, match="catalogue"):
        create(source, tmp_path / "variants.json")
    assert not (tmp_path / "artifacts").exists()


def test_raster_recipe_is_repeatable_and_really_removes_text(tmp_path):
    import pdfplumber
    from reportlab.pdfgen.canvas import Canvas

    from bench.catalogue import file_digest
    from bench.variants import rasterize

    source = tmp_path / "source.pdf"
    pdf = Canvas(str(source), invariant=1)
    pdf.drawString(50, 700, "Invoice: 001")
    pdf.save()
    a, b = tmp_path / "a.pdf", tmp_path / "b.pdf"
    rasterize(source, a, "rotated")
    rasterize(source, b, "rotated")
    assert file_digest(a) == file_digest(b)
    with pdfplumber.open(a) as doc:
        assert doc.pages[0].extract_text() == ""
        assert doc.pages[0].width > doc.pages[0].height


def test_committed_gold_has_valid_schemas_and_complete_leaf_evidence():
    import json
    from pathlib import Path

    from jsonschema import Draft202012Validator, FormatChecker

    from bench.catalogue import digest
    from bench.metrics import leaves
    from docjson.schema import compile_schema

    manifest = json.loads(Path("bench/frozen.json").read_text(encoding="utf-8"))
    assert digest(manifest["cases"]) == manifest["case_set_sha256"]
    for case in manifest["cases"]:
        compile_schema(case["schema"])
        Draft202012Validator(case["schema"], format_checker=FormatChecker()).validate(case["truth"])
        assert digest(case["schema"]) == case["schema_sha256"]
        assert digest(case["truth"]) == case["truth_sha256"]
        assert {p for p, _ in leaves(case["truth"])} == {e["path"] for e in case["evidence"]}
        assert Path(case["annotation_audit"]).is_file()


def test_model_top_candidate_and_any_candidate_are_different_metrics():
    from bench.model import score_suggestions

    case = {
        "schema": {
            "properties": {
                "id": {"type": "string"},
                "qty": {"type": "integer"},
                "items": {"type": "array"},
            }
        },
        "truth": {"id": "001", "qty": 2, "items": [{"sku": "A"}]},
    }
    outcome = {
        "suggestions": [
            {"path": "/id", "text": "1", "model_score": 0.9},
            {"path": "/id", "text": "001", "model_score": 0.8},
            {"path": "/qty", "text": "2.0", "model_score": 0.7},
        ]
    }
    result = score_suggestions(case, outcome)
    assert result["expected"] == 2
    assert result["top_correct"] == 1
    assert result["any_correct"] == 2
    assert result["correct_suggestions"] == 2
    assert result["suggestions"] == 3
    assert score_suggestions(case, {"suggestions": []})["expected"] == 2


def test_fetch_drift_is_a_failure_and_never_replaces_original(tmp_path, monkeypatch):
    import io

    from bench.fetch import fetch

    case = {
        "id": "source",
        "file": "artifacts/public-pdfs/test.pdf",
        "source_url": "https://example.org/test.pdf",
        "sha256": "expected",
    }
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **kw: io.BytesIO(b"changed PDF"))
    results = fetch({"cases": [case]}, tmp_path)
    assert results[0]["status"] == "failed"
    assert "changed" in results[0]["error"]
    assert not (tmp_path / case["file"]).exists()
    assert not list(tmp_path.rglob("*.part"))


def test_model_rejects_baseline_from_other_catalogue(tmp_path, monkeypatch):
    import json

    from bench.catalogue import digest
    from bench.model import comparison_inputs

    monkeypatch.setattr("bench.model.extractor_digest", lambda: "code")
    cases = [{"id": "same-id"}]
    manifest, report = tmp_path / "manifest.json", tmp_path / "report.json"
    manifest.write_text(
        json.dumps({"cases": cases, "case_set_sha256": digest(cases), "extractor_sha256": "code"})
    )
    report.write_text(
        json.dumps(
            {
                "complete": True,
                "cases": cases,
                "case_set_sha256": "another-catalogue",
                "extractor_sha256": "code",
            }
        )
    )
    with pytest.raises(ValueError, match="catalogue"):
        comparison_inputs([report], [manifest])


def test_relocated_extractor_preserves_logical_hash_keys(tmp_path):
    from bench.catalogue import digest, extractor_digest, file_digest

    source = tmp_path / "spikes/baseline/src/docjson/schema.py"
    source.parent.mkdir(parents=True)
    source.write_text("# fictional source\n")
    assert extractor_digest(tmp_path) == digest({"src/docjson/schema.py": file_digest(source)})


def test_extractor_digest_rejects_missing_source_tree(tmp_path):
    import pytest

    from bench.catalogue import extractor_digest

    with pytest.raises(ValueError, match="source"):
        extractor_digest(tmp_path)
