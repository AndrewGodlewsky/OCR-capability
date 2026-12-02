import hashlib
import json

import pytest

from spike2 import assets


def manifest(tmp_path):
    root = tmp_path / "models"
    root.mkdir()
    entries = []
    for name in ("decoder.gguf", "projector.gguf", "template.json"):
        data = name.encode()
        (root / name).write_bytes(data)
        entries.append(
            {"path": name, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
        )
    lock = tmp_path / "trusted.json"
    lock.write_text(json.dumps({"version": 1, "providers": {"qwen": entries}}))
    return root, lock


def test_missing_asset_fails_before_opening_document(tmp_path):
    root, lock = manifest(tmp_path)
    (root / "projector.gguf").unlink()
    with pytest.raises(ValueError, match="asset"):
        assets.verify(lock, root, "qwen")


@pytest.mark.parametrize("name", ["projector.gguf", "template.json"])
def test_changed_projector_or_template_rejected(tmp_path, name):
    root, lock = manifest(tmp_path)
    (root / name).write_bytes(b"changed")
    with pytest.raises(ValueError, match="asset"):
        assets.verify(lock, root, "qwen")


@pytest.mark.parametrize("provider", ["unknown", "https://example.org/model"])
def test_unknown_provider_or_url_rejected(tmp_path, provider):
    root, lock = manifest(tmp_path)
    with pytest.raises(ValueError, match="provider"):
        assets.verify(lock, root, provider)


def test_valid_assets_and_manifest_unchanged(tmp_path):
    root, lock = manifest(tmp_path)
    before = lock.read_bytes()
    result = assets.verify(lock, root, "qwen")
    assert result == hashlib.sha256(before).hexdigest()
    assert lock.read_bytes() == before


@pytest.mark.parametrize(
    "path", ["../secret", "/secret", "https://example.org/m", "a/../../secret", "C:/secret"]
)
def test_manifest_path_cannot_escape(tmp_path, path):
    root, lock = manifest(tmp_path)
    data = json.loads(lock.read_text())
    data["providers"]["qwen"][0]["path"] = path
    lock.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="path"):
        assets.verify(lock, root, "qwen")
