import json
from pathlib import Path

import pytest


def test_grounding_rejects_invented_or_invalid_spans():
    from docjson.gliner import grounded_spans

    text = "Invoice INV-00042"
    response = {
        "entities": {
            "id": [
                {"text": "INV-00042", "start": 8, "end": 17, "confidence": 0.9},
                {"text": "FAKE", "start": 8, "end": 17, "confidence": 1.0},
                {"text": "INV-00042", "start": -2, "end": 17, "confidence": 1.0},
            ]
        }
    }
    spans = grounded_spans(text, response)
    assert len(spans) == 1
    assert spans[0]["text"] == "INV-00042"


def test_missing_model_bundle_fails_before_inference(tmp_path):
    from docjson.gliner import verify_bundle

    with pytest.raises(ValueError, match="manifest"):
        verify_bundle(tmp_path)


def test_model_bundle_hash_mismatch_fails(tmp_path):
    from docjson.gliner import verify_bundle

    (tmp_path / "model.safetensors").write_bytes(b"corrupt")
    (tmp_path / "bundle-manifest.json").write_text(
        json.dumps({"files": [{"path": "model.safetensors", "sha256": "wrong"}]})
    )
    with pytest.raises(ValueError, match="hash"):
        verify_bundle(tmp_path)


@pytest.mark.model
def test_real_model_is_local_and_returns_grounded_identifier(monkeypatch):
    root = Path("models/gliner2-base-v1")
    if not root.exists():
        pytest.skip("Run scripts/download_model.py to provision the optional model")
    pytest.importorskip("gliner2", reason="Install the optional gliner extra")
    import socket

    from docjson.gliner import LocalGLiNER

    def no_network(*args, **kwargs):
        raise AssertionError("Runtime attempted network access")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    model = LocalGLiNER(root)
    result = model.predict("Invoice Number: INV-00042", "Invoice identifier assigned by the seller")
    assert any(r["text"] == "INV-00042" for r in result)
