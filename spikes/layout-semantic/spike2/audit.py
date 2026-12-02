"""Synthetic-only native-call audit for the two initial batch workers."""

import json
import socket
import subprocess
import sys
from pathlib import Path


def forbidden_calls(trace):
    return [
        line
        for line in trace.splitlines()
        if any(call in line for call in ("connect(", "sendto(", "sendmsg("))
        and "AF_INET" in line
        and not ('inet_addr("127.0.0.1")' in line and "htons(18081)" in line)
    ]


def main():
    modules = {"docling": "spike2.worker", "nuextract": "spike2.semantic_smoke"}
    module = modules[sys.argv[1]]
    trace = Path("/tmp/native.trace")
    with Path("/tmp/workload.json").open("wb") as output:
        process = subprocess.run(
            [
                "strace",
                "-f",
                "-e",
                "trace=network",
                "-s",
                "200",
                "-o",
                str(trace),
                sys.executable,
                "-m",
                module,
            ],
            stdout=output,
        )
    calls = trace.read_text()
    blocked = None
    with socket.socket() as probe:
        probe.settimeout(2)
        try:
            probe.connect(("192.0.2.1", 443))
        except OSError as exc:
            blocked = {"errno": exc.errno, "type": type(exc).__name__}
    report = {
        "workload_exit_code": process.returncode,
        "forbidden_initiation_calls": len(forbidden_calls(calls)),
        "forbidden_call_details": forbidden_calls(calls),
        "loopback_model_connects": sum(
            "connect(" in line and 'inet_addr("127.0.0.1")' in line for line in calls.splitlines()
        ),
        "interfaces": socket.if_nameindex(),
        "external_probe_blocked": blocked,
        "scope": "observed workload and descendants only; not host/browser certification",
    }
    print(json.dumps(report))
    if process.returncode or report["forbidden_initiation_calls"] or blocked is None:
        sys.exit(1)


if __name__ == "__main__":
    main()
