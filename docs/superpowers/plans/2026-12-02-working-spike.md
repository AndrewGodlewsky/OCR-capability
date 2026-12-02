# Working document extraction spike implementation plan

> For agentic workers: use `superpowers:executing-plans`. The user explicitly authorizes decisions, implementation, tests, and commits/pushes to main without further approval.

**Goal:** A runnable CPU-only PDF + JSON Schema service and CLI, with source evidence, synthetic samples, repeatable evaluation, Docker deployment, and management documentation.

**Architecture:** Local recognition creates page/word/table records. Schema-driven label matching and table association produce grounded candidates; strict validation decides accepted versus needs_review. An optional GLiNER2 local adapter is evaluated separately. Each HTTP extraction runs in a killable subprocess; artifacts are ephemeral.

**Tech stack:** Python 3.12, FastAPI, jsonschema, pdfplumber, pypdfium2, RapidOCR ONNX Runtime, ReportLab, pytest, Docker; optional GLiNER2/PyTorch.

**Spec:** [intent](../../../intent.md), [decisions](../../../decisions.md). This bounded spike supersedes the enterprise implementation backlog for this delivery; it does not mark that backlog complete.

## Global constraints

- CPU baseline; no external document/model inference APIs. Download dependencies/models only during setup.
- PDF 25 MiB, 50 pages; schema 128 KiB, 100 leaves, depth 5; arrays maxItems <= 1000.
- Closed object root, nested objects, typed scalar leaves, one level of arrays of flat objects. Reject unsupported features.
- Missing or ambiguous requested fields require review. Validate accepted payloads against the original schema.
- Preserve source evidence per scalar value. Do not invent values from defaults or schema constants.
- Commit and push main. Keep model weights and private documents out of Git.

## Review focus

- A native header must not prevent OCR of a scanned table.
- Repeated SKUs and more than 19 rows must retain distinct ordered records.
- Ambiguous/nullable/missing fields and incompatible numeric/date formats must not become false acceptance.
- Malformed/oversized PDF and schema inputs must fail explicitly; unsupported schemas must never fetch references.
- Runtime extraction must work with network disabled and bounded time/resources.

## Tasks and progress ledger

### Task 1 — Schema contract, fixtures, and native extraction

Files: `pyproject.toml`, `uv.lock`, `src/docjson/{schema,recognition,extraction,pipeline}.py`, `evals/generate.py`, `examples/`, `tests/`.

Interfaces: `compile_schema(dict) -> dict`; `recognize(Path) -> Document`; `extract(Document, schema) -> dict`; `run_pipeline(Path, dict) -> dict`.

- [x] Write failing contract/extraction tests for native invoices, nested party fields, typed values, duplicates, missing values, and table records.
- [x] Implement bounded schema compilation, native recognition, evidence and validation; generate fictional source PDFs and truth.
- [x] Add real scanned/mixed OCR integration tests and reject unsupported layouts conservatively.
- [x] Run the suite, record results, commit.

### Task 2 — Usable local service and isolation

Files: `src/docjson/{api,cli,worker}.py`, `src/docjson/static/index.html`, `tests/test_api.py`, `docs/api.md`.

Interfaces: `POST /v1/extract` multipart `pdf` + JSON `schema`; response `status,payload,candidate,evidence,issues,metadata`; `GET /health`; CLI `docjson extract`.

- [x] Write failing API tests: upload, invalid schema/PDF, auth, bounds, subprocess errors/timeouts.
- [x] Implement API, CLI, process isolation, local UI and JSON download.
- [x] Exercise actual HTTP and CLI against fixtures; commit.

### Task 3 — Optional GLiNER2 experiment

Files: `src/docjson/gliner.py`, `scripts/download_model.py`, `tests/test_gliner.py`, model manifest and evaluation report.

- [x] Pin the checkpoint, fetch it locally, inspect the installed API, and write source-grounding tests.
- [x] Implement optional model candidates with strict offset checking and local-only loading. Do not permit model-only guesses to become accepted results.
- [x] Run actual CPU inference and record latency, findings, and limitations; commit.

### Task 4 — Reproducible deployment and evaluation

Files: `Dockerfile`, `compose.yaml`, `.github/workflows/ci.yml`, `evals/run.py`, `docs/evaluation.md`, license inventory.

- [x] Build locked dependencies, run all tests, and evaluate the synthetic corpus.
- [x] Build/run Docker; test native, scan, and mixed extraction with network disabled.
- [x] Record measured outcomes and remaining gaps; commit.

### Task 5 — Handoff and remaining work

Files: `README.md`, `AGENTS.md`, `architecture.md`, `decisions.md`, `intent.md`, `docs/management-brief.md`, `docs/roadmap.md`.

- [x] Provide quick start, demo walkthrough, readable architecture, and management summary.
- [x] Create a prioritized remaining backlog; use GitHub issues for substantial follow-on work if access is available.
- [x] Review the implementation with a fresh reviewer, resolve material findings, run final checks.
- [x] Push main and verify remote commit and CI status. Record any unverified manual UI checks.

## Pre-flight interface review

Tasks 1 -> 2: API and CLI use the same pipeline result contract; no separate extraction logic. Task 1 -> 3: model candidates must map to existing page-local source spans and do not bypass validation. Tasks 1-3 -> 4: Docker must contain OCR artifacts; optional model volume is explicit. Task 4 -> 5: documentation reports measured results, not design targets.

No conflicting interfaces identified. Progress updates and material deviations go below and in decisions.md.

### Execution ledger

- Task 1 complete: commit `7044461` pushed to main. 18 tests passed, including real scanned/mixed OCR and 27 repeated table rows. Fictional PDF render visually inspected. Mixed OCR dropped spaces in a label; flexible label whitespace fixed this without changing recognized values.
- Task 2 complete: API/CLI/UI implemented and exercised through real subprocesses and HTTP. Native invoice accepted; scanned/mixed candidates match truth but require review under D007. Streamed and declared upload bounds, authentication, busy/timeout/error paths have explicit handling. Browser UI interaction remains a manual check.
- Task 3 complete: pinned GLiNER2 2.2.0 and base-v1 snapshot; 845,067,152-byte bundle downloaded and hashed. Actual CPU inference passed with socket connections blocked and in a Linux model container using network none. Five correct scalar suggestions on one invoice after semantic-label adjustment; initial wrong suggestions preserved. No calibrated accuracy claim.
- Task 4 verification: Windows suite 34 passed (including optional model), Linux offline baseline 33 passed / 1 optional-model skip. Nine-document Windows/Linux evaluations: 3 accepted exact matches, 6 review, 0 false acceptances after D007. Initial 2 false acceptances preserved in a separate report. Compose HTTP native/scanned/mixed checks passed. D011 records the interactive bridge/egress distinction.
- Task 5 in progress: root intent/architecture/decisions/agent instructions, management brief, API/deployment/evaluation/license notes and GitHub issues #1-#5 created. Final independent review and CI remain.
- Final review fix pass complete: all six findings addressed with failing-before/passing-after regressions; six Python cases and two Node UI cases. Final suite: Windows 40 passed; Linux network-none 39 passed / 1 model skip. No material finding waived. Scope rulings and exact tests are in `docs/verification.md`; no second reviewer pass was requested.

- Final handoff: implementation, documentation, review fixes, offline/container evaluation and live HTTP regression verified. Final fixes are committed/pushed to main and checked in GitHub Actions at handoff. The service is left running on loopback port 8000. No production readiness claim.
