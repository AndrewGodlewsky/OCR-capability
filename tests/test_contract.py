from copy import deepcopy

import pytest

from evals.generate import example, make_pdf


def test_native_invoice_is_grounded_and_preserves_repeated_rows(tmp_path):
    from docjson.pipeline import run_pipeline

    schema, truth = example(rows=27)
    pdf = tmp_path / "invoice.pdf"
    make_pdf(pdf, schema, truth)
    result = run_pipeline(pdf, schema)
    assert result["status"] == "accepted", result["issues"]
    assert result["payload"] == truth
    assert len(result["payload"]["lineItems"]) == 27
    for ev in result["evidence"].values():
        page = result["pages"][ev["page"] - 1]
        assert page["text"][ev["start"] : ev["end"]] == ev["text"]
        assert len(ev["bbox"]) == 4


@pytest.mark.parametrize("kind", ["packing-list", "shipping-document"])
def test_other_document_families(tmp_path, kind):
    from docjson.pipeline import run_pipeline

    schema, truth = example(kind)
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth)
    assert run_pipeline(pdf, schema)["payload"] == truth


@pytest.mark.parametrize("change", ["missing", "conflict", "nullable", "default"])
def test_unknown_or_ambiguous_values_require_review(tmp_path, change):
    from docjson.pipeline import run_pipeline

    schema, truth = example()
    extra = []
    if change == "conflict":
        extra = ["Grand Total: 555"]
    else:
        del truth["invoiceNumber"]
        if change == "nullable":
            schema["properties"]["invoiceNumber"]["type"] = ["string", "null"]
        if change == "default":
            schema["properties"]["invoiceNumber"]["default"] = "INVENTED"
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth, extra_lines=extra)
    result = run_pipeline(pdf, schema)
    assert result["status"] == "needs_review"
    assert result["payload"] is None
    assert result["issues"]


@pytest.mark.parametrize(
    "extension",
    [
        {"$ref": "https://example.invalid/schema"},
        {"oneOf": [{"type": "string"}]},
        {"pattern": ".*"},
        {"surprise": True},
    ],
)
def test_unsupported_schema_is_rejected(extension):
    from docjson.schema import SchemaError, compile_schema

    schema, _ = example()
    schema["properties"]["invoiceNumber"].update(extension)
    with pytest.raises(SchemaError):
        compile_schema(schema)


def test_limits_and_array_shape():
    from docjson.schema import SchemaError, compile_schema

    schema, _ = example()
    assert compile_schema(schema) == schema
    bad = deepcopy(schema)
    bad["properties"]["lineItems"]["maxItems"] = 1001
    with pytest.raises(SchemaError):
        compile_schema(bad)
    bad = deepcopy(schema)
    bad["additionalProperties"] = True
    with pytest.raises(SchemaError):
        compile_schema(bad)


@pytest.mark.parametrize("raw", ["12/11/2026", "2026-02-30"])
def test_ambiguous_or_impossible_date_requires_review(tmp_path, raw):
    from docjson.pipeline import run_pipeline

    schema, truth = example()
    truth["invoiceDate"] = raw
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth)
    result = run_pipeline(pdf, schema)
    assert result["status"] == "needs_review"
    assert result["payload"] is None


def test_total_does_not_match_subtotal(tmp_path):
    from docjson.pipeline import run_pipeline

    schema, truth = example()
    del truth["totalAmount"]
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth, extra_lines=["Subtotal: 90"])
    assert run_pipeline(pdf, schema)["status"] == "needs_review"


def test_malformed_pdf_fails_explicitly(tmp_path):
    from docjson.pipeline import run_pipeline
    from docjson.recognition import DocumentError

    pdf = tmp_path / "bad.pdf"
    pdf.write_bytes(b"this is not PDF")
    with pytest.raises(DocumentError):
        run_pipeline(pdf, example()[0])


def test_table_continuation_without_header_is_not_silently_omitted(tmp_path):
    from reportlab.pdfgen import canvas

    from docjson.pipeline import run_pipeline
    from evals.generate import closed, field

    schema = closed(
        {
            "items": {
                "type": "array",
                "maxItems": 10,
                "items": closed({"sku": field("SKU"), "quantity": field("Quantity", "integer")}),
            }
        }
    )
    pdf = tmp_path / "continuation.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(50, 700, "SKU")
    c.drawString(250, 700, "Quantity")
    c.drawString(50, 670, "A-01")
    c.drawString(250, 670, "2")
    c.showPage()
    c.drawString(50, 740, "Invoice continuation page")
    c.drawString(50, 700, "A-02")
    c.drawString(250, 700, "3")
    c.save()
    result = run_pipeline(pdf, schema)
    assert result["status"] == "needs_review"
    assert result["payload"] is None
    assert any(i["code"] == "table_coverage" for i in result["issues"])


def test_unknown_optional_property_is_not_silently_omitted(tmp_path):
    from docjson.pipeline import run_pipeline

    schema, truth = example()
    schema["properties"]["customCode"] = {"type": "string", "title": "Custom Code"}
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth)
    result = run_pipeline(pdf, schema)
    assert result["status"] == "needs_review"


def test_input_schema_depth_and_leaf_budgets():
    from docjson.schema import SchemaError, compile_schema
    from evals.generate import closed, field

    with pytest.raises(SchemaError):
        compile_schema(closed({str(i): field(str(i)) for i in range(101)}))
    nested = field("Deep")
    for _ in range(6):
        nested = closed({"child": nested})
    with pytest.raises(SchemaError):
        compile_schema(nested)
