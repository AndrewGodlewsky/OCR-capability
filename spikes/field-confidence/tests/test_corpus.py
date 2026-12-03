import json

from spike3.contract import prepare
from spike3.corpus import generate_corpus


def test_corpus_splits_are_preassigned_and_disjoint(tmp_path):
    manifest = generate_corpus(tmp_path / "corpus")
    assert len(manifest["cases"]) == 48
    sets = {
        split: {c["group"] for c in manifest["cases"] if c["split"] == split}
        for split in ("train", "calibration", "test")
    }
    assert not sets["train"] & sets["calibration"]
    assert not sets["train"] & sets["test"]
    assert not sets["calibration"] & sets["test"]
    assert all(c["pdf_sha256"] and c["truth_sha256"] for c in manifest["cases"])
    for case in manifest["cases"]:
        prepare(case["schema"])
    replay = generate_corpus(tmp_path / "replay")
    assert replay == manifest
    assert json.loads((tmp_path / "corpus/manifest.json").read_text())["cases"] == manifest["cases"]
