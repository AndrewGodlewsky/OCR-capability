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
