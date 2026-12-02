# Local-only confidentiality audit

**Use the protected Docker deployment for sensitive testing.** Its kernel policy blocks new outbound network connections before document-processing code starts. Local API responses are intentionally permitted. This is a concrete containment control, not a claim that every library is incapable of networking or that the entire computer can never leak data.

The audit uses fictional fixtures only. No customer documents, credentials or extracted private data were sent to research sites, cloud inference, packet-analysis services or external testing services. Build/setup still downloads public dependencies and model weights. Public documentation research and GitHub publishing are development activities, separate from the protected runtime.

After the monorepo relocation, a [new real-model audit](monorepo-runtime-audit.json) and [deployed-service smoke](monorepo-deployed-smoke.json) reverified the new build paths and current source bytes. The audit observed zero forbidden initiation calls/workload drops, with deliberate IPv4 probes blocked. Historical evidence below is retained; the IPv6 route and whole-host/browser limitations remain.

## What the audit found

| Finding in the previous spike | Resolution |
|---|---|
| A synthetic TCP connection from the interactive container to an external IP succeeded. Offline operation had been tested, but egress was not blocked. | Container-namespace IPv4/IPv6 OUTPUT deny policy, installed before application imports. Only API replies and the exact local healthcheck destination are allowed. |
| Installed ONNX Runtime 1.32.0 documents telemetry enabled by default, including a native HTTPS provider on supported builds. | `ORT_DISABLE_TELEMETRY=1` before import, plus `disable_telemetry_events()` before OCR sessions for legacy telemetry providers. Kernel enforcement remains the backstop. This finding is not evidence that a document was uploaded. |
| Hugging Face settings are cached at import; late offline flags can be ineffective. | Set flags at package/process startup; refuse model loading if cached offline settings disagree. |
| GLiNER2 includes a hosted API client and permits model-supplied code in generic loaders. | Use only its local class; no cloud fallback. Pin inspected model/config/tokenizer hashes in the application and reject unexpected bundle files. The hosted API exists in the dependency but is not selected. |
| Workers inherited server tokens/proxies; third-party parser/model diagnostics can contain source text. | Worker environment allowlist, discarded stdout/stderr, all CLI modes isolated, generic unexpected HTTP errors. |
| Host/Origin checks and browser response policies were missing. | Local Host and same-origin checks, authentication before multipart spooling, exact script/style CSP hashes, no-store, no-referrer and framing restrictions. |
| Pillow could inspect non-PNG/JPEG formats before rejecting them. | Limit parser dispatch when opening the image. |
| Abrupt termination can bypass ordinary temporary-file cleanup. | Keep API scratch data in bounded container tmpfs, disable container swap/core dumps, and document that host/browser persistence is separate. No secure-erasure claim. |

The original detailed findings are preserved in the [application/function audit](../research/privacy-surface-audit.md) and [dependency/call-path audit](../research/privacy-dependencies-audit.md). Their pre-fix sections describe the old snapshot, not the current controls.

## Enforced boundary

1. Docker creates the service's private network namespace and publishes port 8000 only on the host's `127.0.0.1`.
2. A small root bootstrap loads `deploy/egress.nft` atomically. Any failure stops startup before Python, parsers or model code can execute.
3. The bootstrap switches to UID/GID 10001, clears supplementary groups and all permitted/effective/inheritable/ambient/bounding capabilities, and enables no-new-privileges. Docker's default seccomp policy remains in force.
4. The OUTPUT chain accepts only established TCP replies from port 8000 and connections to the exact in-container `127.0.0.1:8000` health endpoint. It does not permit generic loopback traffic, Docker DNS at `127.0.0.11`, external DNS, HTTPS, QUIC or arbitrary TCP/UDP destinations. There is no `related` exception.
5. The application cannot alter these rules. Startup capabilities belong to the trusted bootstrap; Docker operators can still create privileged diagnostic processes and therefore remain inside the trust boundary.

This policy supports the IPv4 local service. IPv6 outbound initiation is denied; general IPv6 service availability is not promised. Replies carry document data back to the caller by design. Caller identity, host publication settings and the browser still matter.

Kernel mechanics: [Netfilter chain policy and output hooks](https://wiki.nftables.org/wiki-nftables/index.php/Configuring_chains), [privilege dropping with setpriv](https://man7.org/linux/man-pages/man1/setpriv.1.html), [Docker loopback publishing and network scope](https://docs.docker.com/engine/network/port-publishing/). The rules apply to native library sockets as well as Python HTTP libraries; monkeypatching Python alone would not establish that boundary.

## Repeatable dynamic verification

Build the dedicated audit image, then run the synthetic-only harness:

```sh
docker build -f spikes/baseline/Dockerfile --target audit -t docjson-audit .
uv run --project spikes/baseline --extra gliner python scripts/audit_privacy.py --model-dir models/gliner2-base-v1
```

Weights must already be provisioned. Omitting `--model-dir` explicitly omits real model inference and live model-worker sampling. The audit image adds local tracing tools; the normal runtime image does not. The harness creates and removes its own containers and named bridge; it does not alter host firewall rules or other application containers. Failed evidence is retained rather than overwritten.

The harness verifies source bytes inside the tested image, records its ID and installed packages, exercises native/scanned/mixed PDFs, direct PNG/JPEG, strict and best-effort contracts, optional real GLiNER2, CLI modes, malformed inputs, reference rejection and browser/auth boundaries. It combines native network-system-call tracing with packet capture and kernel counters. It samples application privileges and live model-worker privileges. Deliberate TCP/DNS/UDP probes verify blocking separately from ordinary workload observation. Startup without NET_ADMIN and startup with invalid policy must both fail before application execution.

Packet capture must see successful local API traffic as a positive control. The negative packet classifier looks for UDP or initial TCP SYNs to destinations other than the API port; the syscall classifier looks for connect/sendto/sendmsg/sendmmsg with explicit IPv4/IPv6 destinations. Kernel default-deny and counters provide the broader enforcement. An IPv6 `ENETUNREACH` is reported as no available route, not falsely counted as a measured firewall block.

Raw traces, packet captures and synthetic output stay in ignored `artifacts/privacy-<run-id>/`. They contain the synthetic test token and fictional document traffic. **Do not run this tracing harness on sensitive documents:** diagnostics can themselves become sensitive records. A compact evidence report, rather than raw packets, belongs in version control.

The harness makes only its newly created synthetic output directory writable across host/container UIDs and makes completed trace files readable for local inspection. This supports native Linux ownership rules; production retains its restrictive `077` umask and receives no trace mount. Run this development observer on a trusted machine, not beside hostile local users.

## Coverage and limits

### Recorded run: December 2, 2026

The [compact runtime evidence](runtime-audit.json) records **31 completed cases in 107.06 seconds**, including actual CPU GLiNER2 on PDF/PNG and the CLI, nine native/scanned/mixed PDFs, image OCR, rejected requests, a PDF containing a URI/JavaScript action, and a missing-model case that returned unavailable without cloud fallback. Application/deployment bytes inside the pinned image matched the checkout.

| Measurement | Observed result |
|---|---|
| Outbound IPv4/IPv6 initiation calls in traced workloads | **0** |
| Startup / workload firewall drops | **0 / 0** |
| Captured packets (local API positive control) | **553** |
| UDP or non-API initial SYN packets | **0** |
| Deliberate IPv4 TCP/DNS/UDP probes | **5 kernel drops**; external TCP and Docker-DNS TCP could not connect |
| IPv6 probe | No route; does **not** independently prove IPv6 firewall enforcement |
| Startup with missing capability / invalid policy | Both stopped before the application started |
| Application and observed model workers | UID/GID 10001, all capability sets empty, no-new-privileges enabled |
| Unprivileged firewall alteration | Denied |
| Fictional private canary in service logs / leftover API scratch directories | Absent / none |

The [deployed-service smoke record](deployed-smoke.json) separately verifies the normal model Compose service, loopback publication, source correspondence, dropped privileges, strict extraction, real model inference and failed outbound TCP probes. It is not the instrumented packet-capture run. The local instance has a randomly generated API token in ignored `.env`; copy its value into the UI token field for testing and keep it private.

New control code was reviewed alongside the earlier function inventory: `privacy.content_hash`, `is_authorized`, `LocalBoundary.__call__` and its response wrapper; `recognition.create_ocr`; updated worker execution/isolation, CLI dispatch, model verification/loading, provisioning and container bootstrap. The audit harness itself is a development observer with additional permissions, never part of the deployed extraction API. CI repeats the baseline audit without model weights; its result must not be described as a real-model test.

| Layer | Reviewed / enforced | Remaining limit |
|---|---|---|
| Application functions and UI handlers | Function-by-function source review, call-path tracing and targeted regression tests | No proof against every future bug or input |
| Selected library paths | Installed-version local/cloud dispatch, telemetry, downloads, image/PDF parsing, model loading, logging and persistence | Supporting packages and native binaries were not all read or formally verified line by line |
| Deployed Linux runtime | Image/source correspondence, real OCR/model behavior, native-call/packet observations and kernel denial | A bounded test run cannot predict every future library action; enforcement must remain enabled |
| Models | Independent application trust manifest, exact bytes, local loader and read-only mount | Trusted host administrator can replace files; this is not signed artifact distribution or a race-proof host boundary |
| Browser | Fixed same-origin routes, safe text insertion, CSP/no-store and no app storage/analytics | Browser extensions, enhanced spellcheck/translation, session restore, crash reporting and browser network activity were not monitored or controlled |
| Local persistence | Normal cleanup, tmpfs, no container swap, no core dumps, no routine parser diagnostics | Host pagefile/VM paging, endpoint tools, crash collectors and memory remanence remain possible |
| Outputs | Explicit response/download/CLI destinations | Caller can save to OneDrive/Dropbox, a UNC share or another synchronized/network directory |
| Host and supply chain | Pinned Python lock/base image, inventories and recorded image identity | Host compromise, Docker escape, malicious trusted build artifacts, every CVE, covert channels and every native instruction are outside this audit |

No browser automation was used, as requested. Native Windows Python execution is not equivalent to the protected Linux container: flags alone cannot stop all native networking, and an embedding process may import telemetry-enabled libraries before `docjson`. Run sensitive workloads through the documented container; do not label unrestricted direct Python execution “verified no egress.”

## Before using real sensitive documents

- Use the protected Compose profile without privileged mode, host networking, extra mounts, policy/entrypoint overrides or untrusted co-tenants on its network. Keep Docker/host administration trusted.
- Configure a strong local API token. Use an isolated browser profile without unapproved extensions, cloud translation or enhanced spellcheck. Browser and host egress policy must be reviewed separately if the requirement covers the whole PC.
- Keep input, explicit downloads and CLI outputs on encrypted local storage outside synchronized folders and network shares. Define retention for those intentional copies.
- Review host crash reporting, pagefile/VM paging, backups, antivirus/EDR submission and corporate telemetry with the endpoint/security owner. Application flags do not control those products.
- Repeat the audit after dependency, model, deployment or browser-flow changes. For an organizational “nothing leaves this computer” requirement, enforce and validate host-level isolation too; this repository cannot certify unrelated installed software.

The result is a stronger, testable spike containment boundary. Enterprise security approval, hardened endpoint operation, independent penetration testing, supply-chain assurance and production accuracy remain separate work.
