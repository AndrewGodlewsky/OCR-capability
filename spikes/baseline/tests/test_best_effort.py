import json

import pytest

from docjson.schema import SchemaError


def obj(**properties):
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": properties,
        "required": list(properties),
    }


def baseline(candidate=None, text="INV-001 INV-002 0 false", evidence=None):
    return {
        "status": "needs_review",
        "payload": None,
        "candidate": candidate or {},
        "evidence": evidence or {},
        "pages": [{"number": 1, "text": text, "engine": "pdfplumber"}],
        "issues": [],
        "metadata": {"page_count": 1, "seconds": 0.1},
    }


def ev(text, start=0, **extra):
    return {"page": 1, "start": start, "end": start + len(text), "text": text, **extra}


def test_template_values_define_types_never_answers():
    from docjson.best_effort import assemble, request_schema

    template = {
        "supplier": {"custom/id": "DO-NOT-COPY"},
        "net": 99.5,
        "paid": True,
        "unknown": None,
        "items": [{"sku": "EXAMPLE", "quantity": 99}],
    }
    schema = request_schema(template=template)
    assert schema["properties"]["net"]["type"] == "number"
    assert schema["properties"]["paid"]["type"] == "boolean"
    result = assemble(baseline(), schema)
    assert result["data"] == {
        "supplier": {"custom/id": None},
        "net": None,
        "paid": None,
        "unknown": None,
        "items": None,
    }
    assert "/supplier/custom~1id" in result["fields"]
    assert "DO-NOT-COPY" not in json.dumps(result)
    assert result["validation"]["valid"] is False
    assert result["payload"] is None


@pytest.mark.parametrize(
    "template",
    [{"items": []}, {"items": [{"id": ""}, {"id": ""}]}, {"items": [1]}, {"value": float("nan")}],
)
def test_ambiguous_or_nonfinite_templates_rejected(template):
    from docjson.best_effort import request_schema

    with pytest.raises(SchemaError):
        request_schema(template=template)


def test_exactly_one_input_contract_required():
    from docjson.best_effort import request_schema

    with pytest.raises(SchemaError):
        request_schema()
    with pytest.raises(SchemaError):
        request_schema(schema=obj(id={"type": "string"}), template={"id": ""})


def test_native_zero_false_and_missing_have_no_invented_confidence():
    from docjson.best_effort import assemble

    schema = obj(count={"type": "integer"}, paid={"type": "boolean"}, missing={"type": "string"})
    prior = baseline(
        {"count": 0, "paid": False}, evidence={"/count": ev("0", 16), "/paid": ev("false", 18)}
    )
    result = assemble(prior, schema)
    assert result["data"] == {"count": 0, "paid": False, "missing": None}
    assert result["fields"]["/count"]["confidence"]["score"] is None
    assert result["fields"]["/paid"]["status"] == "found"
    assert result["fields"]["/missing"]["status"] == "missing"


def test_highest_valid_grounded_model_candidate_selected_and_conflict_visible():
    from docjson.best_effort import assemble

    schema = obj(id={"type": "string", "minLength": 7})
    prior = baseline({"id": "INV-001"}, evidence={"/id": ev("INV-001")})
    model = {
        "suggestions": [
            {"path": "/id", **ev("INV-001"), "model_score": 0.6},
            {"path": "/id", **ev("INV-002", 8), "model_score": 0.9},
            {"path": "/id", **ev("FAKE"), "model_score": 1.0},
            {"path": "/id", **ev("0", 16), "model_score": 0.99},
        ]
    }
    result = assemble(prior, schema, model)
    field = result["fields"]["/id"]
    assert result["data"]["id"] == "INV-002"
    assert field["confidence"] == {
        "score": 0.9,
        "kind": "model_score",
        "calibrated": False,
        "probability_correct": None,
    }
    assert field["status"] == "ambiguous"
    assert field["alternatives"][0]["value"] == "INV-001"
    assert field["alternative_count"] == 1
    assert field["discarded_candidates"] == 2
    assert result["validation"]["valid"] is True
    assert result["status"] == "best_effort" and result["payload"] is None


def test_equal_values_deduplicated_ties_stable_and_ocr_score_not_promoted():
    from docjson.best_effort import assemble

    schema = obj(id={"type": "string"})
    prior = baseline({"id": "INV-001"}, evidence={"/id": ev("INV-001", ocr_score=0.999)})
    model = {
        "suggestions": [
            {"path": "/id", **ev("INV-002", 8), "model_score": 0.5},
            {"path": "/id", **ev("INV-001"), "model_score": 0.5},
        ]
    }
    field = assemble(prior, schema, model)["fields"]["/id"]
    assert field["value"] == "INV-001"
    assert field["confidence"]["score"] == 0.5
    assert field["alternative_count"] == 1


def test_partial_rows_remain_distinct_and_structure_is_unverified():
    from docjson.best_effort import assemble

    schema = obj(
        items={
            "type": "array",
            "maxItems": 10,
            "items": obj(sku={"type": "string"}, qty={"type": "integer"}),
        }
    )
    prior = baseline(
        {"items": [{"sku": "A", "qty": 0}, {"sku": "A"}]},
        text="A 0 A",
        evidence={"/items/0/sku": ev("A"), "/items/0/qty": ev("0", 2), "/items/1/sku": ev("A", 4)},
    )
    result = assemble(prior, schema)
    assert result["data"]["items"] == [{"sku": "A", "qty": 0}, {"sku": "A", "qty": None}]
    assert result["fields"]["/items/1/qty"]["status"] == "missing"
    assert result["containers"]["/items"]["status"] == "unverified_structure"
    assert result["containers"]["/items"]["confidence"]["score"] is None


def test_invalid_baseline_values_and_missing_evidence_are_not_selected():
    from docjson.best_effort import assemble

    schema = obj(id={"type": "string"}, count={"type": "integer", "minimum": 1})
    prior = baseline({"id": "invented", "count": 0}, evidence={"/count": ev("0", 16)})
    assert assemble(prior, schema)["data"] == {"id": None, "count": None}


def test_image_preparation_and_isolated_extraction(tmp_path):
    import hashlib

    import pypdfium2 as pdfium

    from docjson.worker import run_isolated
    from evals.generate import example, make_pdf

    schema, truth = example()
    pdf, image = tmp_path / "source.pdf", tmp_path / "source.png"
    make_pdf(pdf, schema, truth)
    with pdfium.PdfDocument(str(pdf)) as document:
        page = document[0]
        bitmap = page.render(scale=2)
        bitmap.to_pil().save(image)
        bitmap.close()
        page.close()
    result = run_isolated(image, schema, best_effort=True)
    assert result["status"] == "best_effort"
    assert result["metadata"]["input_sha256"] == hashlib.sha256(image.read_bytes()).hexdigest()
    assert result["metadata"]["input_kind"] == "image"
    assert truth["invoiceNumber"] in result["pages"][0]["text"]
    assert result["payload"] is None


def test_model_failure_is_visible_and_baseline_survives(tmp_path):
    from docjson.best_effort import run_best_effort
    from evals.generate import example, make_pdf

    schema, truth = example()
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth)
    result = run_best_effort(pdf, schema, model_dir=tmp_path / "missing-model")
    assert result["data"] == truth
    assert result["model"]["status"] == "unavailable"
    assert any(i["code"] == "model_unavailable" for i in result["issues"])


def test_cli_best_effort_returns_success_without_approval(tmp_path):
    import subprocess
    import sys

    from evals.generate import example, make_pdf

    schema, truth = example()
    pdf, template, out = tmp_path / "input.pdf", tmp_path / "template.json", tmp_path / "out.json"
    make_pdf(pdf, schema, truth)
    template.write_text('{"invoice_number":"EXAMPLE","unavailable":null}')
    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "docjson.cli",
            "best-effort",
            "--document",
            str(pdf),
            "--template",
            str(template),
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    assert process.returncode == 0, process.stderr
    result = json.loads(out.read_text())
    assert result["data"]["invoice_number"] == truth["invoiceNumber"]
    assert result["data"]["unavailable"] is None
    assert result["payload"] is None


def test_reserved_looking_keys_cannot_collide_with_field_metadata():
    from docjson.best_effort import assemble, request_schema

    result = assemble(baseline(), request_schema(template={"data": "", "confidence": {"score": 0}}))
    assert result["data"] == {"data": None, "confidence": {"score": None}}
    assert set(result["fields"]) == {"/data", "/confidence/score"}


def test_image_pixel_budget_and_format_rejected_before_conversion(tmp_path, monkeypatch):
    from PIL import Image

    from docjson.recognition import DocumentError, recognize_image

    image, output = tmp_path / "source.png", tmp_path / "converted.pdf"
    Image.new("RGB", (4, 4), "white").save(image)
    monkeypatch.setattr("docjson.recognition.MAX_PIXELS", 10)
    with pytest.raises(DocumentError, match="megapixels"):
        recognize_image(image)
    assert not output.exists()
    Image.new("RGB", (2, 2), "white").save(image, format="GIF")
    with pytest.raises(DocumentError, match="PNG/JPEG"):
        recognize_image(image)


def test_jpeg_orientation_applied_before_ocr_geometry(tmp_path, monkeypatch):
    from PIL import Image

    from docjson.recognition import recognize_image

    image = tmp_path / "source.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (120, 60), "white").save(image, exif=exif)
    monkeypatch.setattr("rapidocr_onnxruntime.RapidOCR", lambda **kw: lambda pixels: ([], None))
    doc = recognize_image(image)
    assert doc.pages[0].width == 20
    assert doc.pages[0].height == 40


def test_thresholds_exclude_unknown_scores_and_report_wrong_high_scores():
    from bench.best_effort import threshold_summary

    rows = [
        {"score": None, "status": "found", "correct": True},
        {"score": 0.99, "status": "found", "correct": False},
        {"score": 0.95, "status": "ambiguous", "correct": True},
    ]
    result = threshold_summary(rows, 0.9)
    assert result["selected"] == 2 and result["wrong"] == 1 and result["precision"] == 0.5
    assert threshold_summary(rows, 0.9, True)["precision"] == 0


def test_conflicting_labels_survive_best_effort_but_strict_still_abstains(tmp_path, monkeypatch):
    from reportlab.pdfgen.canvas import Canvas

    from docjson.best_effort import run_best_effort
    from docjson.pipeline import run_pipeline

    pdf = tmp_path / "conflict.pdf"
    canvas = Canvas(str(pdf))
    canvas.drawString(50, 700, "Reference: A")
    canvas.drawString(50, 650, "Reference: B")
    canvas.save()
    schema = obj(reference={"type": "string"})
    strict = run_pipeline(pdf, schema)
    assert strict["payload"] is None and strict["candidate"] == {}
    result = run_best_effort(pdf, schema)
    assert result["data"] == {"reference": "A"}
    assert result["fields"]["/reference"]["status"] == "ambiguous"
    assert result["fields"]["/reference"]["alternatives"][0]["value"] == "B"

    def model(pages, *args, **kwargs):
        start = pages[0]["text"].index("A")
        return {"suggestions": [{"path": "/reference", **ev("A", start), "model_score": 0.99}]}

    monkeypatch.setattr("docjson.gliner.suggest", model)
    result = run_best_effort(pdf, schema, model_dir=tmp_path)
    assert result["fields"]["/reference"]["status"] == "ambiguous"


def test_shared_evidence_marks_every_role_ambiguous():
    from docjson.best_effort import assemble

    schema = obj(seller={"type": "string"}, buyer={"type": "string"})
    model = {
        "suggestions": [
            {"path": "/seller", **ev("Acme"), "model_score": 0.99},
            {"path": "/buyer", **ev("Acme"), "model_score": 0.98},
        ]
    }
    result = assemble(baseline(text="Acme"), schema, model)
    assert result["fields"]["/seller"]["status"] == "ambiguous"
    assert result["fields"]["/buyer"]["status"] == "ambiguous"
    assert result["fields"]["/seller"]["related_fields"] == ["/buyer"]


def test_unresolved_array_has_explicit_missing_status():
    from docjson.best_effort import assemble

    result = assemble(
        baseline(),
        obj(items={"type": "array", "maxItems": 2, "items": obj(sku={"type": "string"})}),
    )
    assert result["data"]["items"] is None
    assert result["containers"]["/items"]["status"] == "missing"


def test_under_limit_camera_jpeg_is_not_inflated_to_a_rejected_pdf(tmp_path, monkeypatch):
    import numpy as np
    from PIL import Image

    from docjson.recognition import recognize_image

    pixels = np.random.default_rng(4).integers(0, 256, (3000, 4000, 3), dtype=np.uint8)
    source = tmp_path / "camera.jpg"
    Image.fromarray(pixels).save(source, quality=80)
    assert source.stat().st_size < 25 * 1024 * 1024
    monkeypatch.setattr("rapidocr_onnxruntime.RapidOCR", lambda **kw: lambda pixels: ([], None))
    document = recognize_image(source)
    assert document.pages[0].width == pytest.approx(4000 / 3)
    assert list(tmp_path.iterdir()) == [source]
