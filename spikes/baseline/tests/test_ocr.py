import pytest

from docjson.pipeline import run_pipeline
from evals.generate import example, make_pdf


@pytest.mark.ocr
@pytest.mark.parametrize("variant", ["scanned", "mixed"])
def test_real_ocr_returns_same_candidate(tmp_path, variant):
    schema, truth = example()
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth, variant=variant)
    result = run_pipeline(pdf, schema)
    assert result["pages"][0]["engine"] == "rapidocr"
    assert result["candidate"] == truth, (result["candidate"], result["issues"], result["pages"])
    for ev in result["evidence"].values():
        assert result["pages"][ev["page"] - 1]["text"][ev["start"] : ev["end"]] == ev["text"]


@pytest.mark.ocr
def test_uncalibrated_ocr_never_automatically_publishes(tmp_path):
    schema, truth = example("shipping-document")
    pdf = tmp_path / "shipping.pdf"
    make_pdf(pdf, schema, truth, variant="scanned")
    result = run_pipeline(pdf, schema)
    assert result["status"] == "needs_review"
    assert result["payload"] is None
    assert any(issue["code"] == "ocr_requires_review" for issue in result["issues"])
