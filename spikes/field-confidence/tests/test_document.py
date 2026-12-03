from pathlib import Path

from PIL import Image
from reportlab.pdfgen import canvas

from spike3.document import canonical_words, read_document


def test_canonical_word_boxes_and_offsets():
    reader = canonical_words(
        [
            {"text": "Invoice", "bbox": [0.1, 0.2, 0.3, 0.25]},
            {"text": "ABC", "bbox": [0.4, 0.2, 0.5, 0.25]},
        ]
    )
    assert reader["text"] == "Invoice ABC"
    assert reader["text"][8:11] == reader["words"][1]["text"]


def test_pdf_render_coordinates_and_native_evidence(tmp_path):
    source = tmp_path / "input.pdf"
    pdf = canvas.Canvas(str(source), pagesize=(300, 400))
    pdf.drawString(30, 350, "Invoice ABC")
    pdf.save()
    document = read_document(source, tmp_path / "pages", ocr=False)
    page = document["pages"][0]
    assert page["number"] == 1
    assert "Invoice" in page["readers"]["native"]["text"]
    assert Path(page["image"]).exists()
    with Image.open(page["image"]) as image:
        assert list(image.size) == page["image_size"]
    assert all(0 <= v <= 1 for w in page["readers"]["native"]["words"] for v in w["bbox"])
