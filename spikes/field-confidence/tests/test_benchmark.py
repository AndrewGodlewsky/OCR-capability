import hashlib
import json

import pytest

from spike3.benchmark import canonical_digest, load_public, verify_file


def test_inventory_rejects_tampering(tmp_path):
    f = tmp_path / "pdf"
    f.write_bytes(b"a")
    verify_file(f, hashlib.sha256(b"a").hexdigest())
    with pytest.raises(ValueError, match="changed"):
        verify_file(f, hashlib.sha256(b"b").hexdigest())


def test_public_cases_keep_all_original_and_variant_denominators():
    import os
    from pathlib import Path

    root = (
        Path(os.environ["SPIKE3_TEST_ROOT"])
        if "SPIKE3_TEST_ROOT" in os.environ
        else Path(__file__).resolve().parents[3]
    )
    cases, _ = load_public(root)
    assert len(cases) == 34
    assert sum(c["set"] == "originals" for c in cases) == 24
    assert len({c["id"] for c in cases}) == 34
    frozen = json.loads((root / "bench/frozen.json").read_text())
    assert canonical_digest(frozen["cases"]) == frozen["case_set_sha256"]
