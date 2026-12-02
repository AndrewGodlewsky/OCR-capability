from pathlib import Path

import pytest

from spike2 import worker


def test_missing_assets_precedes_document_access(tmp_path):
    with pytest.raises(ValueError, match="asset"):
        worker.run(
            {"provider": "docling", "input": str(tmp_path / "does-not-exist.pdf")},
            Path(__file__).parents[1] / "trusted-assets.json",
            tmp_path,
        )


@pytest.mark.parametrize(
    "job",
    [
        {"provider": "unknown", "input": "absent.pdf"},
        {"provider": "native", "input": "https://example.org/x.pdf"},
        {"provider": "native", "input": "absent.pdf", "model_url": "https://example.org"},
    ],
)
def test_unknown_provider_url_and_config_override_rejected(job, tmp_path):
    with pytest.raises(ValueError):
        worker.run(job, tmp_path / "absent.json", tmp_path)
