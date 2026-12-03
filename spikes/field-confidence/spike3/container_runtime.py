"""Host-side batch containment. Never mount a Docker socket inside the workload."""

import json
import os
import re
import subprocess
import time
import uuid
from pathlib import Path


def model_volume_mount(name):
    if not isinstance(name, str) or not re.fullmatch(r"docjson-spike3-[a-z0-9-]{1,60}", name):
        raise ValueError("a bounded spike3 model volume name is required")
    return f"type=volume,src={name},dst=/models,readonly"


def require_local_endpoint(endpoint):
    if not isinstance(endpoint, str) or not endpoint.startswith(("unix:///", "npipe:////./pipe/")):
        raise ValueError("a local Docker socket or named pipe is required")
    return endpoint


def docker_environment():
    env = os.environ.copy()
    context = env.get("DOCKER_CONTEXT")
    if env.get("DOCKER_HOST") and not context:
        require_local_endpoint(env["DOCKER_HOST"])
        return env
    command = ["docker", "context", "inspect"] + ([context] if context else [])
    current = json.loads(subprocess.check_output(command, text=True, timeout=10))[0]
    require_local_endpoint(current["Endpoints"]["docker"]["Host"])
    env.pop("DOCKER_HOST", None)
    env["DOCKER_CONTEXT"] = current["Name"]
    return env


def run_container(
    image: str,
    mounts: list[tuple[Path, str]],
    job: str,
    out: Path,
    timeout: float = 600,
    memory: str = "4g",
    entrypoint: str | None = None,
    command: list[str] | None = None,
    gpu: bool = False,
    model_volume: str | None = None,
) -> dict:
    if not image.startswith("sha256:"):
        raise ValueError("resolve a local immutable image ID before running")
    if not 0 < timeout <= 600 or memory not in {"4g", "6g", "10g", "16g"}:
        raise ValueError("unsupported resource budget")
    docker_env = docker_environment()
    out.mkdir(parents=True, exist_ok=True)
    name = "docjson-spike3-" + uuid.uuid4().hex
    args = [
        "docker",
        "create",
        "--name",
        name,
        "--pull",
        "never",
        "-i",
        "--network",
        "none",
        "--hostname",
        "docjson-spike3",
        "--add-host",
        "docjson-spike3:127.0.0.1",
        "--read-only",
        "--user",
        "10001:10001",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges:true",
        "--memory",
        memory,
        "--memory-swap",
        memory,
        "--cpus",
        "4",
        "--pids-limit",
        "128",
        "--ulimit",
        "core=0",
        "--log-driver",
        "none",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=1073741824,mode=1777",
    ]
    if gpu:
        args += ["--gpus", "all"]
    if model_volume:
        args += ["--mount", model_volume_mount(model_volume)]
    for source, destination in mounts:
        source = source.resolve(strict=True)
        if "," in str(source) or "," in destination or not destination.startswith("/"):
            raise ValueError("invalid bind path")
        args += ["--mount", f"type=bind,src={source},dst={destination},readonly"]
    if entrypoint:
        args += ["--entrypoint", entrypoint]
    args += [image, *(command or [])]
    started = time.monotonic()
    report = {
        "container": name,
        "image": image,
        "status": "failed",
        "memory": memory,
        "cpus": 4,
        "timeout_seconds": timeout,
        "cleanup_confirmed": False,
        "gpu": gpu,
    }
    process = None
    # Exclusive creation protects previous raw observations.
    with (out / "stdout.json").open("xb") as stdout, (out / "stderr.log").open("xb") as stderr:
        try:
            subprocess.run(
                args, check=True, capture_output=True, timeout=min(30, timeout), env=docker_env
            )
            if time.monotonic() - started >= timeout:
                raise subprocess.TimeoutExpired(args, timeout)
            process = subprocess.Popen(
                ["docker", "start", "-a", "-i", name],
                stdin=subprocess.PIPE,
                stdout=stdout,
                stderr=stderr,
                env=docker_env,
            )
            first = True
            while True:
                try:
                    process.communicate(input=job.encode() if first else None, timeout=0.25)
                    report["exit_code"] = process.returncode
                    report["status"] = "completed" if process.returncode == 0 else "failed"
                    if max(stdout.tell(), stderr.tell()) > 16 * 1024 * 1024:
                        report["status"] = "output_limit"
                    if time.monotonic() - started >= timeout:
                        report["status"] = "timeout"
                    break
                except subprocess.TimeoutExpired:
                    first = False
                if time.monotonic() - started >= timeout:
                    report["status"] = "timeout"
                    break
                if max(stdout.tell(), stderr.tell()) > 16 * 1024 * 1024:
                    report["status"] = "output_limit"
                    break
        except subprocess.TimeoutExpired:
            report["status"] = "timeout"
        finally:
            cleanup = subprocess.run(
                ["docker", "rm", "-f", name], capture_output=True, timeout=30, env=docker_env
            )
            report["cleanup_confirmed"] = (
                cleanup.returncode == 0 or b"No such container:" in cleanup.stderr
            )
            if process is not None:
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=10)
            report["seconds"] = time.monotonic() - started
            (out / "run.json").write_text(json.dumps(report, indent=2) + "\n")
            if not report["cleanup_confirmed"]:
                raise RuntimeError(f"container cleanup could not be confirmed: {name}")
    return report
