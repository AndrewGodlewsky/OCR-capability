# Full-schema batch privacy boundary

The supported second-spike runtime keeps document processing inside two sequential Docker containers with `--network none`. The native-call audit observed zero forbidden connection attempts in a mixed-page parser workload and a full-schema NuExtract workload. Both deliberate connections to `192.0.2.1:443` failed with `ENETUNREACH`; the only interface was loopback. [Exact image/source inventories and receipts](spike2-full-runtime-audit.json).

The current receipts use the corrected v2 source-provenance adapter, with exact source inventories verified inside both audit images. The full-schema fictional native invoice is the semantic audit input.

This audit extends the [first-build evidence](../spike2-first-build.md). It covers the invoked pipeline and its descendants, not every unused function in every installed package, every future input, or every application on the host computer.

## Invoked path review

| Path | Data handling and boundary |
|---|---|
| Host CLI and benchmark | Read local PDF/schema/model files and communicate with the local Docker socket or named pipe. Network Docker contexts are refused. The benchmark verifies source bytes inside immutable images before sending any document. No document is sent to GitHub by the runner. |
| Container lifecycle | Namespace isolation exists before Python starts. No published ports, Docker socket, host environment variables or secret files enter the worker. Read-only root and input/model mounts, UID/GID 10001, no capabilities, no-new-privileges, bounded memory/CPU/processes/tmpfs, no swap/core files. The owner enforces the shared deadline and confirms container teardown. |
| Asset admission | Independent pinned hashes are verified before parser/model initialization. Missing or changed files fail instead of invoking provisioning. `provision.py` is an explicit setup-only download operation. |
| PDF parsing | pdfplumber reads original PDF geometry locally. Docling uses explicit local model assets, CPU Torch, English Tesseract CLI, remote services/plugins disabled and picture/code/formula enrichment disabled. It retains source cells and geometry rather than fetching linked document content. |
| OCR/native libraries | Tesseract runs as a child inside the same namespace. The fixed hostname resolves through its local hosts entry, avoiding the known libcurl/LDAP own-hostname DNS side effect. Native tracing includes descendants. The hosts mapping does not replace network isolation. |
| Semantic inference | Pinned llama.cpp reads the local GGUF/projector. Its helper binds unpublished `127.0.0.1:18081` inside the model container. Python transport disables proxy discovery and uses only fixed `/health`, `/tokenize` and `/completion` routes. Model output is data; no tool execution is exposed. |
| Schema and evidence | Bounded schema admission rejects references and unsupported assertions. JSON Schema validation uses local types/format checks. Mapping, numeric normalization, source-span matching, physical-row ordering and scoring are local operations. Duplicate/nonfinite JSON, output truncation and reserved model control tokens are not repaired into accepted results. |
| Local result files | Parser/model stdout, stderr, schemas, candidates and run receipts remain under the selected local output directory. These can contain sensitive content. The program does not delete retained results or establish an organizational retention policy. Private results must not be committed or placed in synchronized folders. |

The full benchmark uses the same no-network runtime for each case. The two traced workloads are observations of typical invoked paths; namespace denial applies to all benchmark cases. No claim is made that a library can never attempt a request or that a malicious parser exploit is impossible. The containment boundary, rather than model/provider configuration flags alone, prevents ordinary outbound traffic.

## What the audit does not certify

The host orchestrator and Docker Desktop are outside the worker namespace. Browser extensions, Codex tools, GitHub operations, operating-system telemetry, endpoint agents, crash reporting, backups and cloud-synchronized folders require their own controls. Explicit package/model/PDF setup downloads occur before processing. The CLI has no interactive HTTP service; an eventual service needs its own authenticated ingress and egress audit.

Model correctness, field confidence, table completeness, dependency vulnerability assessment and full distribution/license readiness are separate questions. This experiment supplies local containment evidence, not an enterprise security certification or an assurance about the entire PC.

## Transport correction verification

After the full comparison, the parser result channel was isolated from provider stdout diagnostics. [Separate fresh audit receipts](spike2-transport-runtime-audit-v1.json) identify the corrected parser/model/audit images and verify their source inventories. Both real workloads completed with zero forbidden initiation calls, loopback-only interfaces, blocked external probes and confirmed teardown. The exact fictional invoice still returned 20 requested values and three ordered rows in 87.4 seconds. The earlier v2 audit and full benchmark remain unchanged. These observations retain the same invoked-path and whole-host limits above.
