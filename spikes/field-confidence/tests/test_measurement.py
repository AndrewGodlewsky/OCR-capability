from spike3.measurement import parse_vram


def test_vram_sampler_rejects_non_numeric_output():
    assert parse_vram("512\n1024\n") == 1536
    assert parse_vram("[Not Supported]") is None
    assert parse_vram("") is None
