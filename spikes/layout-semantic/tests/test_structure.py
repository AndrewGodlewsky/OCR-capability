from io import BytesIO

import pytest
from PIL import Image, ImageDraw
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from spike2.parsers import native


def fixture_pdf(path, mixed=False):
    canvas = Canvas(str(path), pagesize=(612, 792))
    canvas.drawString(40, 740, "Invoice ID: FICTION-217")
    canvas.drawString(40, 710, "Seller: Northwind Fictional")
    canvas.drawString(40, 690, "Buyer: Southwind Fictional")
    canvas.drawString(40, 650, "Repeated value: 42.00")
    canvas.drawString(340, 650, "Repeated value: 42.00")
    picture = Image.new("RGB", (800, 240) if mixed else (100, 100), "white")
    draw = ImageDraw.Draw(picture)
    if mixed:
        draw.text((20, 20), "SKU       Quantity       Amount", fill="black", font_size=30)
        draw.text((20, 90), "AAA           2             42.00", fill="black", font_size=30)
        draw.text((20, 160), "AAA           2             42.00", fill="black", font_size=30)
    else:
        draw.ellipse((5, 5, 95, 95), fill="blue")
    stream = BytesIO()
    picture.save(stream, format="PNG")
    canvas.drawImage(
        ImageReader(stream), 40, 400, width=500 if mixed else 50, height=150 if mixed else 50
    )
    canvas.save()


def test_native_logo_keeps_native_fields(tmp_path):
    pdf = tmp_path / "logo.pdf"
    fixture_pdf(pdf)
    result = native.read_document(pdf, {})
    assert "FICTION-217" in result["pages"][0]["text"]
    assert result["pages"][0]["coverage"] == "needs_ocr"
    assert result["payload"] is None


def test_native_header_with_raster_table_has_explicit_unread_region(tmp_path):
    pdf = tmp_path / "mixed.pdf"
    fixture_pdf(pdf, mixed=True)
    result = native.read_document(pdf, {})
    assert "FICTION-217" in result["pages"][0]["text"]
    assert result["pages"][0]["image_regions"]
    assert result["complete"] is False


def test_repeated_text_keeps_distinct_element_ids(tmp_path):
    pdf = tmp_path / "repeat.pdf"
    fixture_pdf(pdf)
    result = native.read_document(pdf, {})
    words = [w for w in result["elements"] if w["text"] == "42.00"]
    assert len(words) == 2
    assert words[0]["id"] != words[1]["id"]
    assert words[0]["bbox"] != words[1]["bbox"]
    text = result["pages"][0]["text"]
    for word in words:
        assert text[word["start"] : word["end"]] == word["text"]


def test_remote_input_rejected():
    with pytest.raises(ValueError, match="local"):
        native.read_document("https://example.org/a.pdf", {})
