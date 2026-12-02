# Run and operate the spike

## Docker (recommended)

Run `docker compose up --build -d`, then visit `http://localhost:8000`. `docker compose ps` and `docker compose logs --tail 30` show service status. `docker compose down` stops it. The build downloads dependencies; runtime stays local.

The Compose service runs as UID 10001, publishes only loopback port 8000, drops Linux capabilities, disallows privilege escalation, uses a read-only root and a 512 MiB `/tmp`, and limits memory/CPU/processes. It uses a normal bridge so the browser can connect. Docker 29's internal-only network did not publish the host port in this environment; see D011. Apply host/network egress rules for a restricted deployment. Tests use Docker `--network none`, removing networking entirely while allowing CLI extraction.

Image dependencies are resolved in `uv.lock`; the Python base is pinned by digest. Debian system packages are installed from current Bookworm repositories at build time, so system package layers are not bit-for-bit reproducible. Record image digests and inventories for a release; move to a dated Debian snapshot before claiming fully reproducible distribution.

Set `DOCJSON_API_TOKEN` in your environment or an ignored `.env` before starting to require a bearer token on extraction/examples. Restart the service after changing it. Loopback without a token is for a single-user demo. Before exposing it beyond the machine, require authentication and HTTPS, restrict ingress, and apply the production roadmap; a single shared token is not tenant authorization.

## Local Python

`uv sync --frozen --python 3.12`, then `uv run docjson serve`. It listens on 127.0.0.1 by default. Local Python preserves wall-time isolation but does not inherit Docker memory, network or filesystem controls. The optional GLiNER command operates on an already generated result file and loads local weights; it is not an untrusted-document server endpoint.

## Optional model image

Provision weights on the host with the README's explicit download command. Build `docker build --target model -t docjson-model .`. Mount only the required model and input/result locations; never include weights in Git. The model image uses CPU-only PyTorch. A GPU image is not shipped or validated by this spike.

Example offline model smoke test:

```sh
docker run --rm --network none --memory 6g --cpus 4 -v "$PWD/models/gliner2-base-v1:/models:ro" docjson-model python -c "from pathlib import Path; from docjson.gliner import LocalGLiNER; print(LocalGLiNER(Path('/models')).predict('Invoice Number: INV-00042', 'Invoice identifier'))"
```

For PowerShell, use an absolute host path in the volume argument if `$PWD` interpolation differs. The model bundle manifest records the pinned snapshot and SHA-256 of each file. Startup rejects missing/modified listed artifacts. This is consistency checking, not a signature trust mechanism.

## Data lifecycle and failures

Uploads and worker results use temporary directories and are cleaned up after a completed or failed request. No document database or retained history exists. The client must save needed results. Crash/host shutdown can leave operating-system temporary files; apply an OS temp retention policy for sensitive deployments. CLI outputs remain wherever the caller writes them.

Two extraction slots are available. Busy callers receive 429 with Retry-After. Five-minute timeouts kill the child and return 504. Linux CPU limits can terminate a worker earlier, reported as a worker failure. A service restart loses in-flight work. There are no durable retry or idempotency guarantees.

Access logs are disabled and subprocess stdout/stderr are discarded to avoid document text in routine logs. API result bodies still contain sensitive content. Reverse proxies and callers must not log those bodies indiscriminately.

## Troubleshooting

| Symptom | Check |
|---|---|
| Docker daemon unavailable | Start Docker Desktop/engine; confirm `docker info` works |
| Port 8000 already in use | Change the host side of Compose's port mapping |
| Example missing in local install | Run from repository root; `uv run python -m evals.generate`, or set `DOCJSON_EXAMPLES` |
| 401 | Configure the same token in the service and UI/client |
| 422 | Read diagnostic; schema subset and PDF limits are explicit |
| Scanned document needs review | Expected policy, even if all candidate fields look correct |
| Table coverage issue | Every page needs a complete matching table header; cover/continuation pages need review |
| Model import fails | Use `uv sync --frozen --extra gliner`, and retain that extra in subsequent `uv run` commands |
| Model hash mismatch | Re-provision the pinned bundle explicitly; never fetch weights during a request |

Browser UI has not been manually verified through UI automation. HTTP routes and application behavior are tested; perform the README walkthrough in your own browser before presenting.

## Best-effort model-enabled service

After explicit model provisioning, run `docker compose -f compose.yaml -f compose.model.yaml up --build -d`. The overlay builds the CPU model stage, mounts the local bundle read-only at `/models`, sets `DOCJSON_MODEL_DIR`, and allows 6 GB RAM. It retains the base loopback port, process/resource limits and temporary-storage policy. `use_model=true` is per request; absent server configuration returns 503. Default Compose remains the 4 GB baseline profile.

Best-effort supports direct PNG/JPEG OCR as well as PDFs; uploaded files stay under parent-owned request/job cleanup. No converted image file survives a killed child because no image-to-PDF file is created. Caught model exceptions/budget checks can return baseline candidates; a killed/timed-out whole job cannot. [Full contract and score limitations](best-effort.md).
