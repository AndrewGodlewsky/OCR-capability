"""Synthetic-only native network audit of the real worker and every traced descendant."""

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
        and not ('inet_addr("127.0.0.1")' in line and "htons(18083)" in line)
    ]


def main():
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
                "spike3.worker",
            ],
            stdout=output,
        )
    calls = trace.read_text()
    probes = []
    for family, address in (
        (socket.AF_INET, ("192.0.2.1", 443)),
        (socket.AF_INET6, ("2001:db8::1", 443)),
    ):
        blocked = None
        try:
            with socket.socket(family) as probe:
                probe.settimeout(2)
                probe.connect(address)
        except OSError as exc:
            blocked = {"errno": exc.errno, "type": type(exc).__name__}
        probes.append({"family": int(family), "blocked": blocked})
    workload = {}
    if process.returncode == 0:
        workload = json.loads(Path("/tmp/workload.json").read_text())
    report = {
        "workload_exit_code": process.returncode,
        "workload_status": workload.get("status"),
        "field_count": len(workload.get("fields", {})),
        "page_coverage": workload.get("page_coverage"),
        "forbidden_initiation_calls": len(forbidden_calls(calls)),
        "forbidden_call_details": forbidden_calls(calls),
        "loopback_model_connects": sum(
            "connect(" in line and 'inet_addr("127.0.0.1")' in line for line in calls.splitlines()
        ),
        "interfaces": socket.if_nameindex(),
        "external_probes": probes,
        "scope": "observed contained workload and descendants only; not host/browser certification",
    }
    print(json.dumps(report))
    if (
        process.returncode
        or report["forbidden_initiation_calls"]
        or any(p["blocked"] is None for p in probes)
    ):
        sys.exit(1)


if __name__ == "__main__":
    main()
