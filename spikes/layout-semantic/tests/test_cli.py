import pytest

from spike2.cli import prepare_output


def test_previous_observations_not_overwritten(tmp_path):
    out = tmp_path / "run"
    out.mkdir()
    (out / "result.json").write_text("previous result")
    with pytest.raises(FileExistsError):
        prepare_output(out)
    assert (out / "result.json").read_text() == "previous result"


def test_new_output_directory_created(tmp_path):
    out = tmp_path / "new"
    assert prepare_output(out) == out.resolve()
    assert out.is_dir()
