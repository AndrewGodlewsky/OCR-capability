"""Confidentiality regressions; every value and document used here is fictional."""

import base64
import hashlib
import json
import os
import re
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient


def test_privacy_flags_are_set_before_native_runtime_import():
    command = "import docjson,os,sys,json; print(json.dumps([os.environ['ORT_DISABLE_TELEMETRY'],os.environ['HF_HUB_OFFLINE'],os.environ['TORCH_DEVICE_BACKEND_AUTOLOAD'],'onnxruntime' in sys.modules]))"
    env = {**os.environ, "ORT_DISABLE_TELEMETRY": "0", "HF_HUB_OFFLINE": "0"}
    output = subprocess.check_output([sys.executable, "-c", command], env=env, text=True)
    assert json.loads(output) == ["1", "1", "0", False]


def test_worker_does_not_inherit_server_credentials_or_proxies(tmp_path, monkeypatch):
    from docjson.worker import execute

    for key in ("DOCJSON_API_TOKEN", "HF_TOKEN", "HTTPS_PROXY", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(key, "fictional-secret")
    destination = tmp_path / "environment.json"
    execute(
        [
            sys.executable,
            "-c",
            "import os,json,sys;open(sys.argv[1],'w').write(json.dumps(dict(os.environ)))",
            str(destination),
        ]
    )
    env = json.loads(destination.read_text())
    assert not any(
        key in env
        for key in ("DOCJSON_API_TOKEN", "HF_TOKEN", "HTTPS_PROXY", "AWS_SECRET_ACCESS_KEY")
    )
    assert env["ORT_DISABLE_TELEMETRY"] == "1"


def test_local_boundary_blocks_rebinding_and_cross_origin_before_parsing():
    from docjson.api import app

    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        for headers in (
            {"host": "attacker.invalid:8000"},
            {"host": "127.0.0.1.attacker.invalid"},
            {"origin": "https://attacker.invalid"},
            {"origin": "null"},
            {"sec-fetch-site": "cross-site"},
        ):
            response = client.post("/v1/extract", content=b"fictional", headers=headers)
            assert response.status_code == 403
            assert response.headers["cache-control"] == "no-store"
        assert client.get("/health", headers={"origin": "http://127.0.0.1:8000"}).status_code == 200
        assert client.get("/health").status_code == 200


def test_browser_policy_allows_only_bundled_script_and_style():
    from docjson.api import app

    with TestClient(app, base_url="http://localhost:8000") as client:
        response = client.get("/")
        assert response.status_code == 200
        policy = response.headers["content-security-policy"]
        for tag in ("script", "style"):
            source = re.search(rf"<{tag}>([\s\S]*?)</{tag}>", response.text)[1]
            digest = base64.b64encode(
                hashlib.sha256(source.replace("\r\n", "\n").encode()).digest()
            ).decode()
            assert f"'{tag}-src'" not in policy
            assert f"{tag}-src 'sha256-{digest}'" in policy
        assert "connect-src 'self'" in policy and "default-src 'none'" in policy
        assert "'unsafe-inline'" not in policy and "'unsafe-eval'" not in policy
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["x-frame-options"] == "DENY"
        assert client.get("/missing").headers["cache-control"] == "no-store"
        assert ' style="' not in response.text


def test_unexpected_errors_are_generic_and_not_cacheable(monkeypatch):
    from docjson.api import app
    from evals.generate import example

    def fail(*args, **kwargs):
        raise RuntimeError("FICTIONAL-PRIVATE-EXCEPTION")

    monkeypatch.setattr("docjson.api.run_isolated", fail)
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        response = client.post(
            "/v1/extract",
            files={"pdf": ("fake.pdf", b"fictional")},
            data={"schema": json.dumps(example()[0])},
        )
        assert response.status_code == 500
        assert response.headers["cache-control"] == "no-store"
        assert "FICTIONAL-PRIVATE" not in response.text


def test_invalid_token_is_rejected_before_multipart_storage(monkeypatch):
    from docjson.api import app

    async def forbidden(*args, **kwargs):
        raise AssertionError("Multipart parser must not run for rejected authentication")

    monkeypatch.setenv("DOCJSON_API_TOKEN", "fictional-secret")
    monkeypatch.setattr("starlette.formparsers.MultiPartParser.parse", forbidden)
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        response = client.post(
            "/v1/extract", files={"pdf": ("fake.pdf", b"fictional")}, data={"schema": "{}"}
        )
        assert response.status_code == 401
        assert response.headers["cache-control"] == "no-store"


def test_model_manifest_cannot_authorize_its_own_changed_config(tmp_path):
    from docjson.gliner import verify_bundle

    fake = {"repo": "fastino/gliner2-base-v1", "revision": "fake", "files": []}
    (tmp_path / "bundle-manifest.json").write_text(json.dumps(fake))
    with pytest.raises(ValueError, match="trusted"):
        verify_bundle(tmp_path)


def test_ocr_disables_api_telemetry_before_constructing_sessions(monkeypatch):
    import onnxruntime
    import rapidocr_onnxruntime

    from docjson.recognition import create_ocr

    calls = []
    monkeypatch.setattr(onnxruntime, "disable_telemetry_events", lambda: calls.append("disable"))
    monkeypatch.setattr(rapidocr_onnxruntime, "RapidOCR", lambda **kwargs: calls.append("session"))
    create_ocr()
    assert calls == ["disable", "session"]
