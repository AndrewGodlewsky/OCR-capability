import hashlib
import json

import pytest

from spike3.assets import verify_assets
from spike3.contract import loads, prepare


@pytest.mark.parametrize("raw", ['{"a":1,"a":2}', '{"a":NaN}', '{"a":Infinity}'])
def test_reject_ambiguous_json(raw):
    with pytest.raises(ValueError):
        loads(raw)


def test_schema_to_template_keeps_meanings_and_original_constraints():
    schema = {
        "type": "object",
        "properties": {
            "a/b": {"type": "string", "description": "Invoice number", "minLength": 3},
            "amount": {"type": "number", "minimum": 0},
        },
        "required": ["amount"],
        "additionalProperties": False,
    }
    prepared = prepare(schema)
    assert prepared["template"] == {"a/b": "verbatim-string", "amount": "number"}
    assert prepared["schema"] == schema
    assert "Invoice number" in prepared["instructions"]
    assert "/a~1b" in prepared["instructions"]


def test_external_schema_rejected():
    with pytest.raises(ValueError):
        prepare({"$ref": "https://example.org/schema"})


def test_asset_tampering_and_missing_file_fail(tmp_path):
    manifest = {
        "files": [{"path": "model.gguf", "sha256": hashlib.sha256(b"model").hexdigest(), "size": 5}]
    }
    path = tmp_path / "trust.json"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        verify_assets(path, tmp_path)
    (tmp_path / "model.gguf").write_bytes(b"model")
    assert verify_assets(path, tmp_path)["model.gguf"] == manifest["files"][0]["sha256"]
    (tmp_path / "model.gguf").write_bytes(b"other")
    with pytest.raises(ValueError):
        verify_assets(path, tmp_path)


def test_asset_path_cannot_escape_model_root(tmp_path):
    path = tmp_path / "trust.json"
    path.write_text(json.dumps({"files": [{"path": "../outside", "sha256": "a" * 64, "size": 5}]}))
    with pytest.raises(ValueError):
        verify_assets(path, tmp_path)
