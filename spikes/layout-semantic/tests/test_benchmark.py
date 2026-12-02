import json

import pytest

from spike2 import benchmark


def test_timeout_is_retained_without_starting_semantic(tmp_path, monkeypatch):
    calls = []

    def timeout(*args, **kwargs):
        calls.append((args, kwargs))
        return {"status": "timeout", "cleanup_confirmed": True}

    monkeypatch.setattr(benchmark, "run_container", timeout)
    result = benchmark.execute(
        {"schema": {}, "file": "sample.pdf"},
        tmp_path,
        tmp_path,
        {"parser": "p", "semantic": "s"},
        tmp_path / "case",
        "6g",
    )
    assert result["status"] == "timeout" and result["data"] == {}
    assert len(calls) == 1
    assert json.loads((tmp_path / "case/result.json").read_text())["status"] == "timeout"
    assert 0 < calls[0][1]["timeout"] <= 600
    with pytest.raises(FileExistsError):
        benchmark.execute(
            {"schema": {}, "file": "sample.pdf"}, tmp_path, tmp_path, {}, tmp_path / "case", "6g"
        )


def test_semantic_receives_remaining_shared_deadline(tmp_path, monkeypatch):
    times = iter([100, 101, 140, 160])
    monkeypatch.setattr(benchmark.time, "monotonic", lambda: next(times))
    calls = []

    def run(*args, **kwargs):
        calls.append(kwargs["timeout"])
        return {"status": "completed" if len(calls) == 1 else "timeout", "cleanup_confirmed": True}

    monkeypatch.setattr(benchmark, "run_container", run)
    result = benchmark.execute(
        {"schema": {}, "file": "sample.pdf"},
        tmp_path,
        tmp_path,
        {"parser": "p", "semantic": "s"},
        tmp_path / "case",
        "6g",
    )
    assert calls == [599, 560]
    assert result["wall_seconds"] == 60 and result["status"] == "timeout"


def test_changed_frozen_case_set_is_refused_before_any_workload(tmp_path):
    (tmp_path / "bench").mkdir()
    (tmp_path / "bench/frozen.json").write_text(
        json.dumps({"cases": [], "case_set_sha256": "wrong"})
    )
    with pytest.raises(ValueError, match="case set changed"):
        benchmark.load_cases(tmp_path)


def test_stale_image_source_inventory_is_refused(tmp_path, monkeypatch):
    def run(*args, **kwargs):
        out = args[3]
        out.mkdir()
        (out / "stdout.json").write_text('{"spike2/extraction.py":"old"}')
        return {"status": "completed"}

    monkeypatch.setattr(benchmark, "run_container", run)
    with pytest.raises(ValueError, match="image source"):
        benchmark.verify_image("sha256:test", {"spike2/extraction.py": "new"}, tmp_path / "verify")


def test_archived_baseline_candidates_work_without_ignored_raw_files(tmp_path):
    item = {"id": "case", "raw_result": "missing.json"}
    archive = {"case": {"raw_sha256": "hash", "outcome": {"candidate": {"x": "A"}}}}
    value = benchmark.historical_outcome(tmp_path, item, archive)
    assert value["outcome"]["candidate"] == {"x": "A"}
    assert value["raw_sha256"] == "hash"
