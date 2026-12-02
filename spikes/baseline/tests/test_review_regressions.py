from reportlab.pdfgen import canvas

from docjson.pipeline import run_pipeline
from evals.generate import closed, example, field, make_pdf


def test_colon_in_description_does_not_drop_rows(tmp_path):
    schema, truth = example()
    truth["lineItems"][1]["description"] = "Size: XL"
    pdf = tmp_path / "colon.pdf"
    make_pdf(pdf, schema, truth)
    result = run_pipeline(pdf, schema)
    assert result["payload"] == truth
    assert len(result["candidate"]["lineItems"]) == 3


def test_one_source_span_cannot_resolve_two_party_roles(tmp_path):
    schema = closed(
        {"buyer": closed({"name": field("Name")}), "seller": closed({"name": field("Name")})}
    )
    pdf = tmp_path / "parties.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(40, 700, "Name: Contoso Business")
    c.save()
    result = run_pipeline(pdf, schema)
    assert result["payload"] is None
    assert any(i["code"] == "reused_evidence" for i in result["issues"])


def test_same_table_cannot_resolve_two_distinct_arrays(tmp_path):
    from copy import deepcopy

    schema, truth = example()
    schema["properties"]["otherItems"] = deepcopy(schema["properties"]["lineItems"])
    pdf = tmp_path / "two-arrays.pdf"
    make_pdf(pdf, schema, truth)
    result = run_pipeline(pdf, schema)
    assert result["payload"] is None
    assert any(i["code"] == "reused_evidence" for i in result["issues"])


def test_side_by_side_labels_do_not_become_one_value(tmp_path):
    schema = closed({"tracking": field("Tracking")})
    pdf = tmp_path / "columns.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(40, 700, "Tracking: A23")
    c.drawString(300, 700, "Date: 2026-12-02")
    c.save()
    result = run_pipeline(pdf, schema)
    assert result["payload"] is None
    assert any(i["code"] == "inline_fields" for i in result["issues"])


def test_unrequested_table_columns_do_not_bleed_into_sku(tmp_path):
    schema, truth = example()
    pdf = tmp_path / "subset.pdf"
    make_pdf(pdf, schema, truth)
    schema["properties"]["lineItems"]["items"] = closed({"sku": field("SKU")})
    result = run_pipeline(pdf, schema)
    assert result["payload"] is None
    assert any(i["code"] == "unmapped_columns" for i in result["issues"])


def test_numeric_underflow_never_turns_a_printed_number_into_zero(tmp_path):
    schema = closed({"amount": field("Amount", "number")})
    pdf = tmp_path / "small.pdf"
    c = canvas.Canvas(str(pdf), pagesize=(2400, 800))
    c.setFont("Helvetica", 6)
    c.drawString(40, 700, "Amount: 0." + "0" * 399 + "1")
    c.save()
    result = run_pipeline(pdf, schema)
    assert result["payload"] is None
    assert any(i["code"] == "invalid_value" for i in result["issues"])
