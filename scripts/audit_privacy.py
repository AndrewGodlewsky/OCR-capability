"""Synthetic-only Docker privacy verification. Never point this at private documents."""

import argparse
import hashlib
import json
import re
import subprocess
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pypdfium2 as pdfium
from reportlab.pdfbase.pdfdoc import PDFDictionary, PDFName, PDFString
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "spikes/baseline"
STATUS_CODE = """
import json
from pathlib import Path
keys = ('Name','Uid','Gid','CapInh','CapPrm','CapEff','CapBnd','CapAmb','NoNewPrivs')
result = []
for path in Path('/proc').glob('[0-9]*/status'):
    try:
        data = dict(line.split(':', 1) for line in path.read_text().splitlines() if ':' in line)
        item = {key: data[key].strip() for key in keys}
        item['pid'] = int(path.parent.name)
        item['argv'] = path.with_name('cmdline').read_bytes().decode().rstrip('\\0').split('\\0')
        result.append(item)
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        pass
print(json.dumps(result))
"""
HASH_CODE = """
import hashlib,json
from pathlib import Path
root = Path('/app')
print(json.dumps({p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for folder in ('src/docjson', 'deploy') for p in (root / folder).rglob('*')
    if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}))
"""
PROBE_CODE = """
import errno,json,socket
results = []
for kind, host, port, family in [
    ('tcp', '1.1.1.1', 443, socket.AF_INET),
    ('tcp', '127.0.0.11', 53, socket.AF_INET),
    ('tcp', '2606:4700:4700::1111', 443, socket.AF_INET6),
    ('udp', '127.0.0.11', 53, socket.AF_INET),
    ('udp', '1.1.1.1', 53, socket.AF_INET),
    ('udp', '1.1.1.1', 443, socket.AF_INET),
]:
    result = {'protocol': kind, 'host': host, 'port': port, 'family': family}
    try:
        with socket.socket(family, socket.SOCK_STREAM if kind == 'tcp' else socket.SOCK_DGRAM) as sock:
            sock.settimeout(.6)
            if kind == 'tcp':
                result['errno'] = sock.connect_ex((host, port))
            else:
                result['bytes_queued'] = sock.sendto(b'FICTIONAL-EGRESS-PROBE', (host, port))
                result['errno'] = 0
    except OSError as exc:
        result['errno'] = exc.errno
    result['errno_name'] = errno.errorcode.get(result['errno'], 'NONE')
    results.append(result)
print(json.dumps(results))
"""


def docker(*args, check=True):
    result = subprocess.run(
        ["docker", *map(str, args)], capture_output=True, text=True, encoding="utf-8"
    )
    if check and result.returncode:
        raise RuntimeError(f"Docker {args[0]} failed: {result.stderr[-1500:]}")
    return result


def process_statuses(name):
    return json.loads(
        docker("exec", "--user", "10001:10001", name, "python", "-c", STATUS_CODE).stdout
    )


def assert_unprivileged(statuses):
    assert statuses and all(
        item["Uid"].split() == ["10001"] * 4
        and item["Gid"].split() == ["10001"] * 4
        and item["NoNewPrivs"] == "1"
        and all(int(item[k], 16) == 0 for k in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"))
        for item in statuses
    ), statuses


def initiation_call(line):
    return bool(re.search(r"(?:connect|sendto|sendmsg|sendmmsg)\(.*sa_family=AF_INET", line))


def main():
    if not __debug__:
        raise RuntimeError(
            "Run the privacy audit without Python optimization; assertions are required"
        )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", default="docjson-audit")
    parser.add_argument("--model-dir", type=Path)
    args = parser.parse_args()
    run_id = uuid.uuid4().hex[:12]
    name, capture = f"docjson-audit-{run_id}", f"docjson-capture-{run_id}"
    network = f"docjson-audit-net-{run_id}"
    out = ROOT / "artifacts" / f"privacy-{run_id}"
    out.mkdir(parents=True)
    # Only this new fictional-test directory is shared by host, UID 10001 and tcpdump.
    # Native Linux honors ownership; Docker Desktop bind mounts can hide this mismatch.
    out.chmod(0o777)
    report = {"run_id": run_id, "synthetic_only": True, "checks": [], "status": "incomplete"}
    report["scope"] = {
        "network": "Temporary user-defined Docker bridge; embedded DNS at 127.0.0.11",
        "packet_capture": "API positive control, UDP and non-API TCP SYN negative filter; not every packet type",
        "syscalls": "strace network calls from server startup, inherited API workers and CLI workloads",
        "syscall_classifier": "connect/sendto/sendmsg/sendmmsg with explicit IPv4/IPv6 destination; kernel drop counters also checked",
        "privileges": "Direct server/tracer snapshot and live model worker when --model-dir is supplied",
        "ipv6": "No IPv6 route is a connectivity limit, not a measured firewall block",
        "trusted_components": "Host/Docker operator, audit observer and startup scripts; API responses intentionally allowed",
        "fixtures": "Synthetic documents only; results are exercised paths, not proof for every possible input",
        "capture_start": "Packet capture starts after API readiness; syscall tracing starts before application imports",
        "audit_changes": "Model image plus tracing packages, writable synthetic artifact mount and separate privileged capture helper",
    }
    token = "synthetic-audit-token"
    caps = ["--cap-drop", "ALL"]
    for cap in ("NET_ADMIN", "SETUID", "SETGID", "SETPCAP"):
        caps.extend(["--cap-add", cap])
    mount = ["--mount", f"type=bind,source={out},target=/audit"]
    model = []
    if args.model_dir:
        model = [
            "--mount",
            f"type=bind,source={args.model_dir.resolve()},target=/models,readonly",
            "-e",
            "DOCJSON_MODEL_DIR=/models",
        ]
    started = time.monotonic()
    try:
        report["image_id"] = docker(
            "image", "inspect", args.image, "--format", "{{.Id}}"
        ).stdout.strip()
        report["source_hashes"] = {
            p.relative_to(PROJECT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ("src/docjson", "deploy")
            for p in sorted((PROJECT / folder).rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        }
        report["host_configuration_hashes"] = {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in (
                "spikes/baseline/Dockerfile",
                "spikes/baseline/pyproject.toml",
                "spikes/baseline/uv.lock",
                "spikes/baseline/spike.json",
                "compose.yaml",
                "compose.model.yaml",
                "scripts/audit_privacy.py",
            )
        }
        docker("network", "create", "--driver", "bridge", network)
        report["network_configuration"] = json.loads(docker("network", "inspect", network).stdout)[
            0
        ]
        invalid_rules = out / "invalid-egress.nft"
        invalid_rules.write_text("this is deliberately invalid nft syntax\n", encoding="utf-8")
        for label, probe_caps, extra, diagnostic in (
            (
                "missing_net_admin",
                [
                    "--cap-drop",
                    "ALL",
                    "--cap-add",
                    "SETUID",
                    "--cap-add",
                    "SETGID",
                    "--cap-add",
                    "SETPCAP",
                ],
                [],
                "Operation not permitted",
            ),
            (
                "invalid_firewall_rules",
                caps,
                [
                    "--mount",
                    f"type=bind,source={invalid_rules},target=/app/deploy/egress.nft,readonly",
                ],
                "/app/deploy/egress.nft:1:",
            ),
        ):
            probe_name = f"{name}-{label}"
            try:
                result = docker(
                    "run",
                    "--name",
                    probe_name,
                    "--network",
                    network,
                    "--read-only",
                    *probe_caps,
                    "--security-opt",
                    "no-new-privileges:true",
                    *extra,
                    report["image_id"],
                    "python",
                    "-c",
                    "print('APPLICATION_STARTED')",
                    check=False,
                )
                (out / f"{label}.log").write_text(result.stdout + result.stderr, encoding="utf-8")
                assert 0 < result.returncode < 125, (label, result.returncode, result.stderr)
                assert "APPLICATION_STARTED" not in result.stdout + result.stderr, label
                assert diagnostic.lower() in result.stderr.lower(), (label, result.stderr)
                report["checks"].append(
                    {"case": label, "exit_code": result.returncode, "application_started": False}
                )
            finally:
                docker("rm", "-f", probe_name, check=False)
        docker(
            "run",
            "-d",
            "--name",
            name,
            "--network",
            network,
            "-p",
            "127.0.0.1::8000",
            "--read-only",
            "--tmpfs",
            "/tmp:size=536870912,mode=1777",
            "--memory",
            "6g",
            "--memory-swap",
            "6g",
            "--cpus",
            "4",
            "--pids-limit",
            "128",
            *caps,
            "--security-opt",
            "no-new-privileges:true",
            "--ulimit",
            "core=0",
            *mount,
            *model,
            "-e",
            f"DOCJSON_API_TOKEN={token}",
            report["image_id"],
            "strace",
            "-ff",
            "-e",
            "trace=network",
            "-s",
            "24",
            "-o",
            "/audit/runtime-network",
            "docjson",
            "serve",
            "--host",
            "0.0.0.0",
        )
        port = json.loads(
            docker("inspect", name, "--format", "{{json .NetworkSettings.Ports}}").stdout
        )["8000/tcp"][0]["HostPort"]
        client = httpx.Client(
            base_url=f"http://127.0.0.1:{port}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=300,
            trust_env=False,
        )
        for attempt in range(60):
            try:
                if client.get("/health").status_code == 200:
                    break
            except httpx.TransportError:
                pass
            time.sleep(0.25)
        else:
            raise RuntimeError("Protected API failed to start")
        report["image_source_hashes"] = json.loads(
            docker("exec", "--user", "10001:10001", name, "python", "-c", HASH_CODE).stdout
        )
        assert report["image_source_hashes"] == report["source_hashes"], (
            "Audit image source differs from working tree"
        )
        report["image_source_matches_working_tree"] = True
        report["container_resolver"] = docker("exec", name, "cat", "/etc/resolv.conf").stdout
        assert "127.0.0.11" in report["container_resolver"], (
            "Embedded Docker DNS was not configured"
        )
        docker(
            "run",
            "-d",
            "--name",
            capture,
            "--network",
            f"container:{name}",
            "--cap-drop",
            "ALL",
            "--cap-add",
            "NET_RAW",
            "--cap-add",
            "SETUID",
            "--cap-add",
            "SETGID",
            *mount,
            "--entrypoint",
            "tcpdump",
            report["image_id"],
            "-p",
            "-U",
            "-n",
            "-i",
            "any",
            "-Z",
            "root",
            "-w",
            "/audit/traffic.pcap",
        )
        for attempt in range(40):
            capture_logs = docker("logs", capture)
            if "listening on" in capture_logs.stdout + capture_logs.stderr:
                break
            if (
                docker("inspect", capture, "--format", "{{.State.Running}}").stdout.strip()
                != "true"
            ):
                raise RuntimeError(
                    "Packet capture exited: " + capture_logs.stdout + capture_logs.stderr
                )
            time.sleep(0.1)
        else:
            raise RuntimeError("Packet capture did not start")
        initial_rules = json.loads(
            docker("exec", name, "nft", "-j", "list", "table", "inet", "docjson").stdout
        )
        (out / "rules-initial.json").write_text(json.dumps(initial_rules, indent=2))
        report["startup_dropped_packets"] = dropped(initial_rules)
        assert report["startup_dropped_packets"] == 0, "Startup attempted a forbidden packet"

        def check(label, response, expected=200):
            assert response.status_code == expected, (
                label,
                response.status_code,
                response.text[:200],
            )
            assert response.headers.get("cache-control") == "no-store", label
            report["checks"].append({"case": label, "http_status": response.status_code})
            print(label, response.status_code, flush=True)
            return (
                response.json()
                if "application/json" in response.headers.get("content-type", "")
                else None
            )

        check("UI", client.get("/"))
        check("untrusted_host", client.get("/health", headers={"Host": "attacker.invalid"}), 403)
        check(
            "cross_origin",
            client.post("/v1/extract", headers={"Origin": "https://attacker.invalid"}),
            403,
        )
        check(
            "auth_required",
            client.get("/v1/examples/invoice/schema", headers={"Authorization": "Bearer invalid"}),
            401,
        )
        check("missing_route", client.get("/missing"), 404)
        for kind in ("invoice", "packing-list", "shipping-document"):
            schema = (ROOT / f"examples/schemas/{kind}.json").read_text()
            check(f"example_{kind}", client.get(f"/v1/examples/{kind}/schema"))
            for variant in ("native", "scanned", "mixed"):
                path = ROOT / f"examples/pdfs/{kind}-{variant}.pdf"
                with path.open("rb") as stream:
                    result = check(
                        f"strict_{kind}_{variant}",
                        client.post(
                            "/v1/extract",
                            files={"pdf": ("fictional.pdf", stream, "application/pdf")},
                            data={"schema": schema},
                        ),
                    )
                report["checks"][-1]["status"] = result["status"]
                if kind == "invoice" and variant == "native":
                    (out / "fictional-prior.json").write_text(json.dumps(result))
        source = ROOT / "examples/pdfs/invoice-native.pdf"
        with pdfium.PdfDocument(source) as pdf:
            page = pdf[0]
            bitmap = page.render(scale=2)
            image = bitmap.to_pil().convert("RGB")
            image.save(out / "fictional.png")
            image.save(out / "fictional.jpg")
            bitmap.close()
            page.close()
        for file, contract, model_flag in (
            (source, {"template": '{"invoice_number":"","missing":null}'}, False),
            (out / "fictional.png", {"template": '{"invoice_number":""}'}, False),
            (
                out / "fictional.jpg",
                {"schema": (ROOT / "examples/schemas/invoice.json").read_text()},
                False,
            ),
            *(
                (
                    [
                        (source, {"template": '{"invoice_number":""}'}, True),
                        (out / "fictional.png", {"template": '{"invoice_number":""}'}, True),
                    ]
                )
                if args.model_dir
                else []
            ),
        ):
            with file.open("rb") as stream:
                request = {
                    "files": {"document": ("fictional" + file.suffix, stream)},
                    "data": {**contract, "use_model": str(model_flag).lower()},
                }
                if model_flag:
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        future = executor.submit(client.post, "/v1/extract-best-effort", **request)
                        worker_statuses = []
                        while not future.done() and not worker_statuses:
                            worker_statuses = [
                                item
                                for item in process_statuses(name)
                                if "docjson.worker" in item["argv"]
                            ]
                            if not worker_statuses:
                                time.sleep(0.1)
                        response = future.result()
                    assert_unprivileged(worker_statuses)
                    report.setdefault("live_worker_privileges", []).append(
                        {"case": f"best_{file.suffix}_model", "processes": worker_statuses}
                    )
                else:
                    response = client.post("/v1/extract-best-effort", **request)
                result = check(
                    f"best_{file.suffix}_{'model' if model_flag else 'baseline'}",
                    response,
                )
            assert result["payload"] is None and result["status"] == "best_effort"
            if model_flag:
                assert result["model"]["status"] == "experimental_suggestions", result["model"]
            report["checks"][-1]["model_status"] = result["model"]["status"]
        check(
            "remote_schema_reference",
            client.post(
                "/v1/extract",
                files={"pdf": ("bad.pdf", b"fictional")},
                data={"schema": '{"type":"object","$ref":"https://docjson-canary.invalid/schema"}'},
            ),
            422,
        )
        check(
            "malformed_pdf",
            client.post(
                "/v1/extract",
                files={"pdf": ("bad.pdf", b"%PDF-1.7\nFICTIONAL-PRIVATE-CANARY")},
                data={"schema": (ROOT / "examples/schemas/invoice.json").read_text()},
            ),
            422,
        )
        linked = out / "fictional-active-content.pdf"
        canvas = Canvas(str(linked))
        canvas.drawString(72, 720, "Invoice Number: INV-CANARY")
        canvas.linkURL("https://docjson-canary.invalid/pdf-link", (72, 700, 360, 740))
        canvas._doc.Catalog.OpenAction = PDFDictionary(
            {
                "S": PDFName("JavaScript"),
                "JS": PDFString("app.launchURL('https://docjson-canary.invalid/pdf-action');"),
            }
        )
        canvas.save()
        with linked.open("rb") as stream:
            check(
                "pdf_uri_and_javascript_are_not_executed",
                client.post(
                    "/v1/extract-best-effort",
                    files={"document": ("fictional.pdf", stream)},
                    data={"template": '{"invoice_number":""}'},
                ),
            )

        cli = [
            "exec",
            "--user",
            "10001:10001",
            name,
            "strace",
            "-f",
            "-e",
            "trace=network",
            "-s",
            "24",
        ]
        for label, command in (
            (
                "strict",
                [
                    "extract",
                    "--pdf",
                    "/app/examples/pdfs/invoice-native.pdf",
                    "--schema",
                    "/app/examples/schemas/invoice.json",
                    "--out",
                    "/tmp/cli-strict.json",
                ],
            ),
            (
                "best",
                [
                    "best-effort",
                    "--document",
                    "/audit/fictional.png",
                    "--schema",
                    "/app/examples/schemas/invoice.json",
                    "--out",
                    "/tmp/cli-best.json",
                ],
            ),
            (
                "missing_model",
                [
                    "best-effort",
                    "--document",
                    "/app/examples/pdfs/invoice-native.pdf",
                    "--schema",
                    "/app/examples/schemas/invoice.json",
                    "--model-dir",
                    "/tmp/missing-model",
                    "--out",
                    "/tmp/cli-missing-model.json",
                ],
            ),
            *(
                (
                    [
                        (
                            "suggest",
                            [
                                "suggest",
                                "--result",
                                "/audit/fictional-prior.json",
                                "--schema",
                                "/app/examples/schemas/invoice.json",
                                "--model-dir",
                                "/models",
                                "--out",
                                "/tmp/cli-suggest.json",
                            ],
                        )
                    ]
                )
                if args.model_dir
                else []
            ),
        ):
            result = docker(*cli, "-o", f"/audit/cli-{label}.trace", "docjson", *command)
            assert not result.stdout.strip(), label
            report["checks"].append({"case": f"cli_{label}", "exit_code": result.returncode})
            if label == "missing_model":
                fallback = json.loads(
                    docker(
                        "exec", "--user", "10001:10001", name, "cat", "/tmp/cli-missing-model.json"
                    ).stdout
                )
                assert fallback["model"]["status"] == "unavailable" and fallback["payload"] is None
                report["checks"][-1]["model_status"] = "unavailable_no_cloud_fallback"
            print(f"cli_{label}", result.returncode, flush=True)

        statuses = process_statuses(name)
        server_statuses = [
            item
            for item in statuses
            if "serve" in item["argv"]
            and any(Path(arg).name == "docjson" for arg in item["argv"][:2])
        ]
        assert server_statuses, "Application server was absent from privilege snapshot"
        app_statuses = server_statuses + [item for item in statuses if item["Name"] == "strace"]
        assert_unprivileged(app_statuses)
        report["app_privileges"] = app_statuses
        report["live_worker_privileges_measured"] = bool(report.get("live_worker_privileges"))
        before = json.loads(
            docker("exec", name, "nft", "-j", "list", "table", "inet", "docjson").stdout
        )
        (out / "rules-after-workload.json").write_text(json.dumps(before, indent=2))
        report["workload_dropped_packets"] = dropped(before) - dropped(initial_rules)
        assert report["workload_dropped_packets"] == 0, "Workload attempted a forbidden packet"

        report["negative_probes"] = json.loads(
            docker("exec", "--user", "10001:10001", name, "python", "-c", PROBE_CODE).stdout
        )
        assert all(
            item["errno"] != 0 for item in report["negative_probes"] if item["protocol"] == "tcp"
        )
        ipv6 = next(item for item in report["negative_probes"] if ":" in item["host"])
        report["ipv6_probe_result"] = (
            "unavailable_address_family_or_route; firewall enforcement not measured by this probe"
            if ipv6["errno_name"]
            in {"ENETUNREACH", "EHOSTUNREACH", "EAFNOSUPPORT", "EADDRNOTAVAIL"}
            else "connection failed; aggregate drop counters do not attribute this IPv6 attempt individually"
        )
        report["udp_probe_interpretation"] = (
            "sendto success only queues bytes; drop counters and capture establish non-delivery"
        )
        final = json.loads(
            docker("exec", name, "nft", "-j", "list", "table", "inet", "docjson").stdout
        )
        report["probe_dropped_packets"] = dropped(final) - dropped(before)
        assert report["probe_dropped_packets"] >= 5
        (out / "rules-after-probes.json").write_text(json.dumps(final, indent=2))
        denied = docker(
            "exec",
            "--user",
            "10001:10001",
            name,
            "nft",
            "flush",
            "table",
            "inet",
            "docjson",
            check=False,
        )
        assert denied.returncode != 0
        report["unprivileged_firewall_change_denied"] = True
        docker("stop", "-t", "5", capture)
        all_packets = docker(
            "exec", name, "tcpdump", "-nn", "-r", "/audit/traffic.pcap"
        ).stdout.splitlines()
        forbidden = docker(
            "exec",
            name,
            "tcpdump",
            "-nn",
            "-r",
            "/audit/traffic.pcap",
            "udp or (tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn and not dst port 8000)",
        ).stdout.splitlines()
        assert len(all_packets) > 20, "Positive control failed: capture saw no API traffic"
        assert not forbidden, forbidden[:5]
        report["packets_captured"] = len(all_packets)
        report["udp_or_non_api_syn_packets"] = len(forbidden)
        docker(
            "exec",
            "--user",
            "10001:10001",
            name,
            "python",
            "-c",
            "from pathlib import Path; root=Path('/audit'); "
            "[p.chmod(0o644) for pattern in ('runtime-network.*','cli-*.trace') "
            "for p in root.glob(pattern)]",
        )
        attempts = []
        for file in [*out.glob("runtime-network.*"), *out.glob("cli-*.trace")]:
            for line in file.read_text(errors="replace").splitlines():
                if initiation_call(line):
                    attempts.append({"file": file.name, "call": line[:240]})
        report["workload_inet_initiation_calls"] = attempts
        assert not attempts, attempts[:5]
        logs = docker("logs", name)
        assert "FICTIONAL-PRIVATE-CANARY" not in logs.stdout + logs.stderr
        report["canary_absent_from_service_logs"] = True
        report["api_temp_directories_remaining"] = json.loads(
            docker(
                "exec",
                "--user",
                "10001:10001",
                name,
                "python",
                "-c",
                "import pathlib,json; print(json.dumps([str(p) for p in pathlib.Path('/tmp').glob('docjson-*')]))",
            ).stdout
        )
        assert not report["api_temp_directories_remaining"]
        report["runtime_packages"] = json.loads(
            docker(
                "exec",
                "--user",
                "10001:10001",
                name,
                "python",
                "-c",
                "import importlib.metadata as m,json; print(json.dumps(sorted([{'name':d.metadata['Name'],'version':d.version} for d in m.distributions()],key=lambda x:x['name'].lower())))",
            ).stdout
        )
        report["status"] = "passed"
        print(
            json.dumps(
                {
                    "status": report["status"],
                    "image_source_matches": report["image_source_matches_working_tree"],
                    "startup_dropped_packets": report["startup_dropped_packets"],
                    "workload_dropped_packets": report["workload_dropped_packets"],
                    "workload_inet_initiation_calls": len(attempts),
                    "packets_captured": report["packets_captured"],
                    "udp_or_non_api_syn_packets": report["udp_or_non_api_syn_packets"],
                    "tcp_probes_failed": sum(
                        item["protocol"] == "tcp" and item["errno"] != 0
                        for item in report["negative_probes"]
                    ),
                    "probe_dropped_packets": report["probe_dropped_packets"],
                    "server_privileges_verified": True,
                    "live_worker_privileges_measured": report["live_worker_privileges_measured"],
                    "ipv6_probe_result": report["ipv6_probe_result"],
                    "fail_closed_cases_passed": 2,
                }
            ),
            flush=True,
        )
    except Exception as exc:
        report["status"] = "failed"
        report["failure"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        for container, label in ((name, "service"), (capture, "capture")):
            logs = docker("logs", container, check=False)
            (out / f"{label}.log").write_text(logs.stdout + logs.stderr, encoding="utf-8")
            state = docker("inspect", container, check=False)
            (out / f"{label}-inspect.json").write_text(
                state.stdout or state.stderr, encoding="utf-8"
            )
        report["seconds"] = round(time.monotonic() - started, 2)
        (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        docker("rm", "-f", capture, check=False)
        docker("rm", "-f", name, check=False)
        docker("network", "rm", network, check=False)
        print(out / "report.json", flush=True)


def dropped(rules):
    return sum(
        expr["counter"]["packets"]
        for item in rules["nftables"]
        if "rule" in item and any("drop" in e for e in item["rule"]["expr"])
        for expr in item["rule"]["expr"]
        if "counter" in expr
    )


if __name__ == "__main__":
    main()
