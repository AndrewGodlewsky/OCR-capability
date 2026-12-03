from spike3.provenance import confidence_signature, runtime_inventory


def test_confidence_identity_changes_with_image_and_runtime(tmp_path):
    for name in ("engine.sha256", "ocr-assets.sha256", "debian-packages.txt"):
        (tmp_path / name).write_text("first")
    runtime = runtime_inventory(tmp_path)
    first = confidence_signature({}, {}, True, False, "sha256:" + "a" * 64, runtime)
    assert first != confidence_signature({}, {}, True, False, "sha256:" + "b" * 64, runtime)
    (tmp_path / "ocr-assets.sha256").write_text("changed")
    assert first != confidence_signature(
        {}, {}, True, False, "sha256:" + "a" * 64, runtime_inventory(tmp_path)
    )
