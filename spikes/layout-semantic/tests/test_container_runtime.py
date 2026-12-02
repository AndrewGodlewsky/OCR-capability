import json
import subprocess
import time

import pytest

from spike2.container_runtime import run_container


@pytest.mark.integration
def test_deadline_kills_owned_container_and_children(tmp_path):
    image = subprocess.check_output(
        ["docker", "image", "inspect", "docjson-layout-docling:dev", "--format", "{{.Id}}"],
        text=True,
    ).strip()
    report = run_container(
        image,
        [],
        "",
        tmp_path,
        timeout=2,
        entrypoint="python",
        command=["-c", "import subprocess,time; subprocess.Popen(['sleep','90']); time.sleep(90)"],
    )
    assert report["status"] == "timeout"
    check = subprocess.run(["docker", "inspect", report["container"]], capture_output=True)
    assert check.returncode != 0
    assert report["cleanup_confirmed"] is True


@pytest.mark.integration
def test_container_boundary_and_success(tmp_path):
    image = subprocess.check_output(
        ["docker", "image", "inspect", "docjson-layout-docling:dev", "--format", "{{.Id}}"],
        text=True,
    ).strip()
    report = run_container(
        image,
        [],
        "",
        tmp_path,
        entrypoint="python",
        command=[
            "-c",
            "import json,os,socket; from pathlib import Path; "
            "print(json.dumps({'uid':os.getuid(),'interfaces':socket.if_nameindex(),"
            "'status':Path('/proc/self/status').read_text()}))",
        ],
    )
    assert report["status"] == "completed"
    result = json.loads((tmp_path / "stdout.json").read_text())
    assert result["uid"] == 10001
    assert result["interfaces"] == [[1, "lo"]]
    assert "CapEff:\t0000000000000000" in result["status"]
    assert report["cleanup_confirmed"] is True


@pytest.mark.integration
def test_fast_oversized_output_is_not_success(tmp_path, monkeypatch):
    communicate = subprocess.Popen.communicate

    def wait_for_actual_exit(process, *args, **kwargs):
        kwargs["timeout"] = 5
        return communicate(process, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "communicate", wait_for_actual_exit)
    image = subprocess.check_output(
        ["docker", "image", "inspect", "docjson-layout-docling:dev", "--format", "{{.Id}}"],
        text=True,
    ).strip()
    report = run_container(
        image,
        [],
        "",
        tmp_path,
        entrypoint="python",
        command=["-c", "import sys;sys.stdout.write('x'*(17*1024*1024))"],
    )
    assert report["status"] == "output_limit"
    assert report["cleanup_confirmed"] is True


@pytest.mark.integration
def test_expired_creation_never_starts_workload(tmp_path, monkeypatch):
    image = subprocess.check_output(
        ["docker", "image", "inspect", "docjson-layout-docling:dev", "--format", "{{.Id}}"],
        text=True,
    ).strip()
    run = subprocess.run
    started = []
    popen = subprocess.Popen

    def delayed_create(args, **kwargs):
        result = run(args, **kwargs)
        if args[:2] == ["docker", "create"]:
            time.sleep(1)
        return result

    def observe_start(args, **kwargs):
        if args[:2] == ["docker", "start"]:
            started.append(args)
        return popen(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", delayed_create)
    monkeypatch.setattr(subprocess, "Popen", observe_start)
    report = run_container(
        image,
        [],
        "",
        tmp_path,
        timeout=1,
        entrypoint="python",
        command=["-c", "print('should not start')"],
    )
    assert not started
    assert report["status"] == "timeout"
    assert report["cleanup_confirmed"] is True
