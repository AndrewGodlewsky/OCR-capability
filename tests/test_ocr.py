import pytest

from docjson.pipeline import run_pipeline
from evals.generate import example, make_pdf


@pytest.mark.ocr
@pytest.mark.parametrize("variant", ["scanned", "mixed"])
def test_real_ocr_returns_same_payload(tmp_path, variant):
    schema, truth = example()
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth, variant=variant)
    result = run_pipeline(pdf, schema)
    assert result["pages"][0]["engine"] == "rapidocr"
    assert result["payload"] == truth, (result["candidate"], result["issues"], result["pages"])
    for ev in result["evidence"].values():
        assert result["pages"][ev["page"] - 1]["text"][ev["start"] : ev["end"]] == ev["text"]
