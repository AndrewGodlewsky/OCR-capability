import json
import sys

import pytest
from fastapi.testclient import TestClient

from evals.generate import example, make_pdf


@pytest.fixture
def client():
    from docjson.api import app

    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        yield client


def test_upload_uses_real_isolated_pipeline(client, tmp_path):
    schema, truth = example()
    pdf = tmp_path / "source.pdf"
    make_pdf(pdf, schema, truth)
    response = client.post(
        "/v1/extract",
        files={"pdf": ("invoice.pdf", pdf.read_bytes(), "application/pdf")},
        data={"schema": json.dumps(schema)},
    )
    assert response.status_code == 200, response.text
    assert response.json()["payload"] == truth


def test_api_rejects_malformed_inputs(client):
    files = {"pdf": ("bad.pdf", b"not PDF", "application/pdf")}
    response = client.post("/v1/extract", files=files, data={"schema": "{broken"})
    assert response.status_code == 422
    response = client.post("/v1/extract", files=files, data={"schema": json.dumps(example()[0])})
    assert response.status_code == 422
    assert "traceback" not in response.text.lower()


def test_token_required_when_configured(client, monkeypatch):
    monkeypatch.setenv("DOCJSON_API_TOKEN", "test-secret")
    assert client.get("/health").status_code == 200
    assert client.get("/v1/examples/invoice/schema").status_code == 401
    assert (
        client.get(
            "/v1/examples/invoice/schema", headers={"Authorization": "Bearer test-secret"}
        ).status_code
        == 200
    )


def test_ui_and_sample_routes(client):
    assert "PDF" in client.get("/").text
    assert client.get("/v1/examples/invoice/schema").json()["type"] == "object"
    assert client.get("/v1/examples/invoice/native").content.startswith(b"%PDF")
    assert client.get("/v1/examples/not-a-sample/native").status_code == 404


def test_large_body_rejected_before_parsing(client):
    response = client.post(
        "/v1/extract", content=b"", headers={"content-length": str(27 * 1024 * 1024)}
    )
    assert response.status_code == 413


def test_streamed_body_limit_without_content_length(client):
    def chunks():
        yield b'--test-boundary\r\nContent-Disposition: form-data; name="pdf"; filename="big.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
        for _ in range(28):
            yield b"x" * 1024 * 1024
        yield b"\r\n--test-boundary--\r\n"

    response = client.post(
        "/v1/extract",
        content=chunks(),
        headers={"content-type": "multipart/form-data; boundary=test-boundary"},
    )
    assert response.status_code == 413


def test_worker_timeout_reaps_child():
    from docjson.worker import WorkerError, execute

    with pytest.raises(WorkerError, match="timed out"):
        execute([sys.executable, "-c", "import time; time.sleep(20)"], timeout=0.1)


def test_worker_nonzero_fails_without_disclosing_stderr():
    from docjson.worker import WorkerError, execute

    with pytest.raises(WorkerError, match="failed") as exc:
        execute([sys.executable, "-c", "import sys; print('PRIVATE',file=sys.stderr);sys.exit(4)"])
    assert "PRIVATE" not in str(exc.value)


def test_best_effort_template_has_shaped_data_and_no_approved_payload(client, tmp_path):
    schema, truth = example()
    pdf = tmp_path / "invoice.pdf"
    make_pdf(pdf, schema, truth)
    response = client.post(
        "/v1/extract-best-effort",
        files={"document": ("invoice.pdf", pdf.read_bytes(), "application/pdf")},
        data={"template": json.dumps({"invoice_number": "NEVER-COPY", "other": {"missing": 0}})},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "best_effort" and result["payload"] is None
    assert result["data"]["invoice_number"] == truth["invoiceNumber"]
    assert result["data"]["other"] == {"missing": None}
    assert result["fields"]["/invoice_number"]["confidence"]["score"] is None
    assert result["validation"]["valid"] is False


def test_best_effort_rejects_ambiguous_contract_and_unconfigured_model(client, monkeypatch):
    monkeypatch.delenv("DOCJSON_MODEL_DIR", raising=False)
    files = {"document": ("bad.pdf", b"not PDF", "application/pdf")}
    response = client.post(
        "/v1/extract-best-effort",
        files=files,
        data={"template": '{"id":""}', "schema": json.dumps(example()[0])},
    )
    assert response.status_code == 422
    response = client.post(
        "/v1/extract-best-effort", files=files, data={"template": '{"id":""}', "use_model": "true"}
    )
    assert response.status_code == 503
    monkeypatch.setenv("DOCJSON_API_TOKEN", "test-secret")
    assert (
        client.post(
            "/v1/extract-best-effort", files=files, data={"template": '{"id":""}'}
        ).status_code
        == 401
    )
