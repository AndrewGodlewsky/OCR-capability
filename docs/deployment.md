# Run and operate the spike

## Docker (recommended)

Run `docker compose up --build -d`, then visit `http://localhost:8000`. `docker compose ps` and `docker compose logs --tail 30` show service status. `docker compose down` stops it. The build downloads dependencies; runtime stays local.

Compose publishes only loopback port 8000. Before Python starts, a small root bootstrap installs an IPv4/IPv6 kernel OUTPUT policy in the container's own network namespace. It permits TCP replies from the API and the exact internal healthcheck destination; it blocks new external TCP, UDP/DNS, QUIC and other outbound traffic. It does not allow Docker's loopback DNS proxy. Firewall setup failure stops startup. The bootstrap then switches to UID/GID 10001 and permanently drops every capability. The application cannot change the policy.

Startup receives only NET_ADMIN, SETUID, SETGID and SETPCAP, with no-new-privileges and Docker's default seccomp policy retained. The running application/children have none of these capabilities. Docker operators remain trusted: `docker exec` otherwise starts with container-configured privileges, so diagnostic commands should explicitly use `--user 10001:10001`. Healthchecks perform the same privilege drop. Do not use host networking, add privileged mode, override the entrypoint, mount the Docker socket, or attach untrusted containers to the service network.

The read-only root, 512 MiB `/tmp` tmpfs, CPU/process limits, zero core-dump limit and equal memory/swap limits reduce local persistence. Base memory is 4 GB; the model overlay is 6 GB with swap disabled at the container cgroup. Host paging, Docker Desktop's VM, browser state and endpoint software remain outside this control. The [privacy audit](security/privacy-audit.md) explains enforcement, measurements and remaining boundaries. This supersedes D011's original lack of egress enforcement without relying on the internal-only bridge that failed in this environment.

Image dependencies are resolved in `uv.lock`; the Python base is pinned by digest. Debian system packages are installed from current Bookworm repositories at build time, so system package layers are not bit-for-bit reproducible. Record image digests and inventories for a release; move to a dated Debian snapshot before claiming fully reproducible distribution.

Set `DOCJSON_API_TOKEN` in your environment or an ignored `.env` before starting to require a bearer token on extraction/examples. Restart the service after changing it. Authentication now runs before multipart parsing. Loopback without a token is for a single-user demo; use a strong token for sensitive testing. Host/Origin guards accept only local addresses and same-origin browser requests. Nonlocal hosting is outside this deployment contract and needs a separately reviewed design; a single shared token is not tenant authorization.

## Local Python

Development only: `uv sync --project spikes/baseline --frozen --python 3.12`, then `uv run --project spikes/baseline docjson serve`. It listens on 127.0.0.1 by default. Local Python preserves wall-time isolation and privacy flags but does not inherit Docker memory, network or filesystem controls. Do not assume native Windows execution has the protected container's egress guarantee. Use the protected Docker service for sensitive tests. All CLI modes, including GLiNER suggestions, use an isolated child whose parser/model diagnostics are discarded.

## Optional model image

Provision weights on the host with the README's explicit download command. Build `docker build -f spikes/baseline/Dockerfile --target model -t docjson-model .`. Mount only the required model and input/result locations; never include weights in Git. The model image uses CPU-only PyTorch. A GPU image is not shipped or validated by this spike.

Example offline model smoke test:

```sh
docker run --rm --network none --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --memory 6g --memory-swap 6g --cpus 4 --ulimit core=0 --no-healthcheck --entrypoint python -v "$PWD/models/gliner2-base-v1:/models:ro" docjson-model -c "from pathlib import Path; from docjson.gliner import LocalGLiNER; print(LocalGLiNER(Path('/models')).predict('Invoice Number: INV-00042', 'Invoice identifier'))"
```

This one-off CLI example bypasses the firewall bootstrap only because Docker removes networking entirely with `--network none`; it explicitly uses a non-root identity. For interactive use, keep Compose's entrypoint. For PowerShell, use an absolute host path in the volume argument if `$PWD` interpolation differs. An independent manifest packaged in `src/docjson/trusted-model.json` pins the snapshot and hashes. Missing, modified, self-redeclared or unexpected model files are rejected. This constrains model-supplied code paths but does not replace trusted image/model distribution or host immutability.

## Data lifecycle and failures

Uploads and worker results use temporary directories and are cleaned up after ordinary request completion/failure. Abrupt parent termination can bypass cleanup; under Compose those files remain only on the container's tmpfs until it is unmounted. Native Python temp files can remain on host disk. No document database or retained history exists. CLI outputs, full results and browser downloads intentionally persist; use an encrypted, unsynchronized local directory, never a network share or cloud-synced folder. Unlinking or unmounting is not a secure-memory-erasure guarantee.

Two extraction slots are available. Busy callers receive 429 with Retry-After. Five-minute timeouts kill the child and return 504. Linux CPU limits can terminate a worker earlier, reported as a worker failure. A service restart loses in-flight work. There are no durable retry or idempotency guarantees.

Access logs are disabled and subprocess stdout/stderr are discarded to avoid document text in routine logs. API result bodies still contain sensitive content. Reverse proxies and callers must not log those bodies indiscriminately.

## Troubleshooting

| Symptom | Check |
|---|---|
| Docker daemon unavailable | Start Docker Desktop/engine; confirm `docker info` works |
| Port 8000 already in use | Change the host side of Compose's port mapping |
| Example missing in local install | Run from repository root; `uv run --project spikes/baseline python -m evals.generate`, or set `DOCJSON_EXAMPLES` |
| 401 | Configure the same token in the service and UI/client |
| 403 | Use localhost/127.0.0.1 and same-origin requests; remote Host/Origin values are rejected |
| Container exits at nftables setup | Keep the documented bootstrap capabilities and supported Docker Linux kernel; do not bypass the failing boundary |
| 422 | Read diagnostic; schema subset and PDF limits are explicit |
| Scanned document needs review | Expected policy, even if all candidate fields look correct |
| Table coverage issue | Every page needs a complete matching table header; cover/continuation pages need review |
| Model import fails | Use `uv sync --project spikes/baseline --frozen --extra gliner`, and retain that extra in subsequent `uv run` commands |
| Model hash mismatch | Re-provision the pinned bundle explicitly; never fetch weights during a request |

Browser UI has not been manually verified through UI automation. HTTP routes and application behavior are tested; perform the README walkthrough in your own browser before presenting.

## Best-effort model-enabled service

After explicit model provisioning, run `docker compose -f compose.yaml -f compose.model.yaml up --build -d`. The overlay builds the CPU model stage, mounts the local bundle read-only at `/models`, sets `DOCJSON_MODEL_DIR`, and allows 6 GB RAM. It retains the base loopback port, process/resource limits and temporary-storage policy. `use_model=true` is per request; absent server configuration returns 503. Default Compose remains the 4 GB baseline profile.

Best-effort supports direct PNG/JPEG OCR as well as PDFs; uploaded files stay under parent-owned request/job cleanup. No converted image file survives a killed child because no image-to-PDF file is created. Caught model exceptions/budget checks can return baseline candidates; a killed/timed-out whole job cannot. [Full contract and score limitations](best-effort.md).
