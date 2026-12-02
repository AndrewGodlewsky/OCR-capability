"""Exercise the parser process boundary without loading an extraction model."""

import json
import subprocess
import sys

import pytest


@pytest.mark.parametrize("fail", [False, True])
def test_parser_diagnostics_never_contaminate_result_channel(fail):
    code = r"""
import atexit
import logging
import os
import subprocess
import sys
import types
from spike2 import worker

if sys.platform == "win32":
    sys.modules["resource"] = types.SimpleNamespace(
        RUSAGE_SELF=0, getrusage=lambda _: types.SimpleNamespace(ru_maxrss=1)
    )
logger = logging.getLogger("cached-stdout-handler")
logger.addHandler(logging.StreamHandler(sys.stdout))
logger.setLevel(logging.WARNING)

def noisy_parser(*args):
    logger.warning("cached-logger-diagnostic")
    print("python-print-diagnostic")
    os.write(1, b"native-fd-diagnostic\n")
    subprocess.run([sys.executable, "-c", "print('child-process-diagnostic')"], check=True)
    atexit.register(print, "shutdown-diagnostic")
    if sys.argv[1] == "fail":
        raise RuntimeError("parser-failed-diagnostic")
    return {"example": "\u20b9", "measurement": {}}

worker.run = noisy_parser
worker.main()
"""
    result = subprocess.run(
        [sys.executable, "-c", code, "fail" if fail else "success"],
        input='{"provider":"native","input":"fictional.pdf"}',
        text=True,
        encoding="utf-8",
        capture_output=True,
        timeout=20,
    )
    if fail:
        assert result.returncode != 0
        assert result.stdout == ""
        assert "parser-failed-diagnostic" in result.stderr
    else:
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)["example"] == "\u20b9"
    for marker in (
        "cached-logger-diagnostic",
        "python-print-diagnostic",
        "native-fd-diagnostic",
        "child-process-diagnostic",
        "shutdown-diagnostic",
    ):
        assert marker in result.stderr
        assert marker not in result.stdout
