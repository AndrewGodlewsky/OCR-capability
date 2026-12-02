import hashlib
import json
from pathlib import Path

import pytest

from spike2 import provision


def test_cached_asset_is_verified_without_network(tmp_path):
    data = b"known asset"
    (tmp_path / "asset").write_bytes(data)
    item = {
        "path": "asset",
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "url": "https://huggingface.co/example/model/resolve/" + "a" * 40 + "/asset",
    }
    assert provision.fetch(item, tmp_path) == tmp_path / "asset"


def test_bad_cached_asset_is_not_overwritten(tmp_path):
    (tmp_path / "asset").write_bytes(b"user data")
    item = {"path": "asset", "size": 3, "sha256": "a" * 64, "url": "https://example.org"}
    with pytest.raises(ValueError, match="existing"):
        provision.fetch(item, tmp_path)
    assert (tmp_path / "asset").read_bytes() == b"user data"


@pytest.mark.parametrize(
    "url",
    [
        "http://huggingface.co/x",
        "https://example.org/x",
        "https://huggingface.co/a/b/resolve/main/x",
    ],
)
def test_download_requires_pinned_publisher_url(tmp_path, url):
    with pytest.raises(ValueError, match="URL"):
        provision.fetch({"path": "asset", "size": 3, "sha256": "a" * 64, "url": url}, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_repository_manifest_has_pinned_downloads():
    data = json.loads((Path(__file__).parents[1] / "trusted-assets.json").read_text())
    assert data["providers"]
    for items in data["providers"].values():
        for item in items:
            assert provision.valid_url(item["url"])
