"""Killable per-request process with normal-path cleanup; crashes need ephemeral storage."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from . import PRIVACY_ENV


class WorkerError(RuntimeError):
    pass


def execute(command, timeout=300):
    inherited = {"PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "TMPDIR"}
    env = {
        **{key: value for key, value in os.environ.items() if key.upper() in inherited},
        **PRIVACY_ENV,
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "OMP_NUM_THREADS": "2",
        "MKL_NUM_THREADS": "2",
    }
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    # No document contents are captured in logs, including third-party parser diagnostics.
    with subprocess.Popen(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, creationflags=flags
    ) as process:
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            process.kill()
            process.wait()
            raise WorkerError("Extraction timed out; child process terminated") from exc
        if process.returncode:
            raise WorkerError("Extraction worker failed")


def run_isolated(
    pdf: Path, schema: dict, timeout=300, *, best_effort=False, model_dir=None, suggestions=False
):
    with tempfile.TemporaryDirectory(prefix="docjson-job-") as folder:
        root = Path(folder)
        request = root / "schema.json"
        output = root / "result.json"
        request.write_text(json.dumps(schema), encoding="utf-8")
        command = [
            sys.executable,
            "-m",
            "docjson.worker",
            str(pdf.resolve()),
            str(request),
            str(output),
        ]
        if best_effort or suggestions:
            command.append("--suggestions" if suggestions else "--best-effort")
            if model_dir is not None:
                command.append(str(Path(model_dir).resolve()))
        execute(command, timeout)
        if not output.exists():
            raise WorkerError("Extraction worker produced no result")
        result = json.loads(output.read_text(encoding="utf-8"))
        if "error" in result:
            from .recognition import DocumentError

            raise DocumentError(result["error"])
        return result


def main():
    if sys.platform == "linux":
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))
    from .pipeline import run_pipeline
    from .recognition import DocumentError
    from .schema import SchemaError

    pdf, schema_path, out = map(Path, sys.argv[1:4])
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        if sys.argv[4:5] == ["--suggestions"]:
            from .gliner import suggest

            prior = json.loads(pdf.read_text(encoding="utf-8"))
            result = suggest(prior["pages"], schema, sys.argv[5])
        elif sys.argv[4:5] == ["--best-effort"]:
            from .best_effort import run_best_effort

            result = run_best_effort(pdf, schema, sys.argv[5] if len(sys.argv) > 5 else None)
        else:
            result = run_pipeline(pdf, schema)
    except (DocumentError, SchemaError) as exc:
        result = {"error": str(exc)}
    out.write_text(json.dumps(result, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
