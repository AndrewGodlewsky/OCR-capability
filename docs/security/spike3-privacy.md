# Field-confidence runtime privacy review

This review covers the third spike's supported contained batch path. Final evidence is being assembled; the preflight real-model audit passed. It does not certify the Windows host, Docker daemon, browser, GPU driver or arbitrary future workloads.

## Enforced boundary

The host CLI first admits a bounded schema and verifies that Docker uses a local Unix socket or Windows named pipe. It creates an immutable-image container with `--pull never --network none` before starting Python. The worker runs as UID/GID 10001 with all capabilities dropped, no-new-privileges, a read-only root and read-only document/schema/model mounts. There is no Docker socket or host credential mount. Four CPU cores, 10 GiB RAM with no additional swap, 128 processes, a 1 GiB temporary filesystem and a 600-second document deadline bound the job. Failed jobs and output-limit failures remain failures; cleanup is checked.

The local inference endpoint binds only to `127.0.0.1:18083` inside that isolated network namespace and publishes no host port. Its unauthenticated API is not an externally reachable service. GPU access is explicit and expands the trusted computing base. A preflight inspection of the running document container confirmed these effective settings, including read-only model-volume access.

## Application and dependency paths

| Path | Data and invoked functionality | Network and storage assessment |
|---|---|---|
| `contract`, vendored `schema`, jsonschema | Validate caller JSON; construct a typed extraction template; validate output constraints | External references and unsupported keywords are rejected before extraction. No resolver fetch is used. Defaults are not inserted. |
| `document`, PDFium, pdfplumber/pdfminer | Parse the local PDF, render every admitted page, retain native words and coordinates | Local file handles and temporary images. The application does not invoke interactive PDF actions, links or embedded attachments. Native PDF parsers remain security-sensitive dependencies. |
| Pillow and Tesseract/Leptonica | Handle rendered page pixels and recognize local words/boxes | Tesseract receives a local file path and fixed English traineddata. No remote OCR option. The subprocess has the worker's constrained environment and network namespace. |
| `assets` | Stream SHA-256 over every required model asset before inference | Missing or changed assets fail; this module has no download fallback. Read-only weights can be host bind mounts or an explicitly provisioned local Docker volume. |
| `engine`, llama.cpp, CUDA | Read local GGUF weights; process inline page-image data; generate JSON | Fixed loopback URL with proxy use disabled. No caller URL or remote image fetch is passed. RPC, connector, OpenSSL, subprocess and UI features are disabled at build configuration. The codebase contains capabilities beyond those exercised by this worker; containment remains the enforcement mechanism. |
| `extraction`, `verification` | Merge page groups, preserve repeated rows, associate printed evidence, reread bounded scalar candidates | Pure local processing plus the same loopback engine. Source matches are evidence signals, not proof of business-role correctness. No repair service or external verifier. |
| `confidence`, NumPy, SciPy, scikit-learn | Local feature arithmetic, logistic regression, sigmoid calibration and JSON parameter inference | No hosted classifier or dataset fetch. Artifacts use numeric JSON parameters rather than executable pickle files. Training labels are joined only by evaluation code. |
| `measurement`, NVIDIA tools | Sample GPU memory and read process/container memory counters | Local driver queries; no document content is passed to `nvidia-smi`. GPU memory is whole-device usage and can include other host workloads. |
| `worker`, `container_runtime` | Receive local input, reserve stdout for one JSON result, capture diagnostics, enforce deadline and remove the container | Results return explicitly to the initiating host process. Raw output, evidence and logs can contain document data and are retained in the caller's output directory. They are not encrypted by this spike. |
| `provision`, `stage_models`, Docker/uv build | Download pinned public assets during setup, verify hashes, optionally copy weights into a fresh volume | Setup is deliberately separate from document processing. These commands need network only for acquisition/build. Never give them sensitive PDFs. Existing model volumes are preserved rather than overwritten. |
| Benchmark/report/presentation tools | Score saved observations, write local JSON/Markdown/HTML, embed local fonts | No hosted analysis, analytics script, external font or CDN dependency is part of the delivered reports. Publishing source/results to GitHub is an explicit owner-authorized development action; sensitive customer documents must never enter that workflow. |

## What the tests establish

The preflight traced the actual GPU model worker and its native descendants, including rendering, OCR, inference and scalar rereading. It observed zero forbidden IPv4/IPv6 initiation calls, only the loopback interface, and blocked deliberate external IPv4 and IPv6 probes. Missing assets caused a failure before model startup with zero loopback model connections and zero external initiation calls. Classifier training/inference and final-image audits are separate checks to record alongside the final comparison.

`strace -f -e trace=network` observes the exercised system calls; it is not a proof about every branch of every library. Network denial is enforced independently of Python monkey-patching or telemetry preferences. Offline environment flags are supplementary. GPU/host compromise, kernel flaws, malicious administrators, local result access and host-side backups/sync are outside this container assurance claim. A production review must also address patching, document retention, encrypted storage, authentication, tenant separation and operational monitoring.

## License and inventory boundary

NuExtract3's pinned official weights carry Apache-2.0; llama.cpp carries MIT. Tesseract, PDFium, pdfplumber, Pillow, NumPy/SciPy/scikit-learn and transitive packages have their own terms. NVIDIA's container and driver terms are separate; an open model license does not relicense CUDA. The runtime inventory records installed versions, available package license metadata, engine and OCR asset hashes, and Debian package versions. Package metadata is a starting point for enterprise review, not legal approval or a vulnerability audit. Preserve notices and assess redistribution terms before shipping a product image.
