# Self-hosted Document Extraction Implementation Plan

> Enterprise backlog, retained as a future direction. The current delivery follows [the bounded spike plan](2026-12-02-working-spike.md). Unchecked tasks here are not claims about the working spike's completeness.

> **For agentic workers:** Use `superpowers:executing-plans` to implement this plan task by task. Delegate only when the user or applicable instructions authorize it. Checkboxes track future implementation, not work completed during planning.

**Goal:** Accept a PDF and supported JSON Schema and return an evidence-backed JSON payload entirely on customer infrastructure.

**Architecture:** Local PDF recognition and table reconstruction feed an application-owned document representation. GLiNER2 proposes field candidates; deterministic code associates records, normalizes values, enforces policy, and validates output. A single-container profile precedes a production API/worker/PostgreSQL deployment.

**Tech Stack:** Python (initial compatibility target 3.12), FastAPI, Pydantic, jsonschema, pdfplumber, pypdfium2, Docling, RapidOCR/ONNX Runtime CPU, GLiNER2/PyTorch, SQLite/PostgreSQL, Docker.

**Spec:** [Self-hosted service design](../../self-hosted-document-extraction-design.md). Read it first; it defines contract semantics, limits, security, licensing, and acceptance targets. [GLiNER2 assessment](../../research/gliner2-assessment.md) contains pinned source/checkpoint references and limitations.

**Status:** Planning deliverable only. No service, model inference, corpus, or benchmark has been built. Recommendations are ready for review, not represented as approved production SLAs.

## Global constraints

- CPU baseline; GPU optional; no external document/model inference APIs.
- Pilot limits: 25 MiB/file, 50 pages, 128 KiB/schema, 100 leaf fields, nesting depth 5, 1,000 rows/array.
- One logical document/request; English printed PDFs first; native, scanned, and mixed pages.
- Draft 2020-12 supported subset exactly as defined in design section 6; reject unsupported constructs.
- Defaults: generation, calculation, unit conversion, and partial publication disabled; source evidence required.
- Accepted results must validate against the caller's original accepted schema. Missing/ambiguous fields never trigger invented values.
- Every model/config/tokenizer/runtime artifact pinned; offline startup and execution tested with network denied.
- Parser work isolated; no concurrent PDFium calls across threads; tenant-scoped storage and authorization.
- Product code is future work. Do not treat example outputs or estimated targets as benchmark results.

## Review focus

- A native header over a scanned table must not skip OCR: Task 3 mixed-page test.
- An address longer than GLiNER2's span limit must not be truncated and accepted: Tasks 4 and 5.
- More than 19 rows and repeated SKUs must remain complete and correctly grouped: Task 6.
- A stale worker must not publish after cancellation, deletion, or lease replacement: Task 8.
- A nullable field does not authorize acceptance of ambiguity, and an unknown array is not empty: Task 5.

## Repository map

The current repository contains only its initial README and these planning documents. Proposed code layout:

```text
pyproject.toml, uv.lock
src/docjson/
  domain.py                 # common immutable records and state enums
  schema.py                 # supported schema compilation and field policies
  recognition.py            # native/OCR/layout routing and canonical mapping
  gliner.py                 # local model adapter and chunk/source mapping
  tables.py                 # row instances, continuations, column semantics
  validation.py             # evidence, normalization, business rules, JSON validation
  pipeline.py               # end-to-end orchestration and effective policy
  cli.py                    # local pipeline/evaluation entry points
  api.py                    # authenticated HTTP routes and publication checks
  jobs.py                   # acceptance, claims, leases, state transitions
  storage.py                # artifacts and checksum operations
  persistence.py            # SQLite/PostgreSQL implementations
  review.py                 # immutable correction workflow
  telemetry.py              # redacted stage metrics and audit events
  review_templates/         # minimal server-rendered review interface
migrations/
evals/
  generate.py, runner.py, metrics.py
  schemas/, manifests/, truth/, reports/
tests/
  unit/, contract/, integration/, security/, deployment/
deploy/
  Dockerfile, Dockerfile.gpu, compose.yaml, compose.gpu.yaml
  entrypoint.sh, model-manifest.json, download-models.py
docs/
  api.md, schema-support.md, deployment.md, operations.md
  licenses/, decisions/, runbooks/
```

Prefer these focused modules initially; split further only when a module becomes difficult to maintain. Do not add adapters for unused vendors.

## Shared interfaces

Task 1 defines records in `domain.py`. UUID-like IDs are opaque strings; source offsets use page-local Unicode code points. Persistent and API representations are versioned.

| Type | Required information |
|---|---|
| `Limits` | All admission, schema, image-pixel, stage-time, and job-time bounds |
| `ExtractionPolicy` | Effective permissions, per-field rules, locale, business profile, review/partial behavior, policy version |
| `FieldSpec` | Path/pattern, description, type, required/nullability, constraints, parent/record scope |
| `CompiledSchema` | Original schema/hash, field specs, array definitions, compiled constraints |
| `SourceSpan` | Page/span IDs, raw text, half-open offsets, boxes, engine, transform references |
| `DocumentIR` | Document/page metadata, canonical text/spans/blocks/tables, coverage, provenance |
| `RecordSet` | Ordered table rows/cells, record IDs, continuation links, completeness and uncertainty |
| `Candidate` | Concrete field/record path, source spans, raw value, score, method, model revision, optional assembly trace |
| `ExtractionOutcome` | Status, optional publishable payload, candidate diagnostics, field evidence, validation errors, complete coverage flag |
| `JobRequest` | Tenant, immutable document reference/hash, compiled schema, effective policy, request fingerprint |
| `JobLease` | Job/attempt IDs, tenant, expiry, fencing token, request, completed artifact references |
| `ArtifactRef` | Tenant, opaque storage key, checksum, media type, size, format version |
| `ReviewPatch` | Expected revision, concrete field/record edits, reviewer identity, evidence references, reason |

Core signatures (synchronous CPU functions run outside the API event loop):

```python
compile_schema(schema: dict, policy: ExtractionPolicy, limits: Limits) -> CompiledSchema
recognize(pdf_path: Path, limits: Limits, config: RecognitionConfig) -> DocumentIR
associate_records(doc: DocumentIR, schema: CompiledSchema) -> RecordSet
extract_candidates(doc: DocumentIR, schema: CompiledSchema, records: RecordSet) -> list[Candidate]
validate_and_build(doc: DocumentIR, schema: CompiledSchema,
                   candidates: list[Candidate], records: RecordSet,
                   policy: ExtractionPolicy) -> ExtractionOutcome
run_pipeline(request: JobRequest, context: PipelineContext) -> ExtractionOutcome
```

`RecognitionConfig` names exact native/OCR/layout artifacts, language, DPI and page routing settings. `PipelineContext` contains local model instances, limits, artifact store, progress/cancellation callbacks and the calibration version. Task 1 defines both; subsequent tasks populate them. The model adapter owns no HTTP client for hosted inference.

## Task 1: Establish the reproducible local foundation

**Dependencies:** none. **Files:** `pyproject.toml`, `uv.lock`, `src/docjson/domain.py`, `deploy/model-manifest.json`, `deploy/download-models.py`, `docs/licenses/`, `tests/integration/test_model_bundle.py`.

**Produces:** Shared records, validated CPU dependency lock, frozen artifact manifest, and an offline loader smoke test.

- [ ] Resolve Python 3.12 Linux CPU packages in an isolated environment. Pin exact compatible releases; compare the installed GLiNER2 wheel with the researched source APIs before relying on them.
- [ ] Define the shared records and immutable schema/model/policy identifiers. Validate canonical serialization and hash stability with dictionary key-order permutations.
- [ ] Build a download manifest recording repository/revision/file SHA-256, license declaration, tokenizer, encoder config, OCR/layout/table assets, and notices. Start with the pinned base-v1 snapshot in the research note.
- [ ] Write `test_model_bundle_complete_and_offline`: missing tokenizer/config/weights fails with the exact missing asset; full bundle loads from local paths and extracts a short labeled identifier with all network attempts denied. Write it before implementing the bundle loader.
- [ ] Run `uv run pytest tests/integration/test_model_bundle.py -v`; require offline success, explicit failure for incomplete bundles, and a dependency/license inventory with no unresolved required artifact.
- [ ] Record raw model-file bytes and measured loaded RSS separately. Do not use README parameter estimates as RAM measurements. Commit the foundation without private data or model binaries unless repository policy explicitly permits binaries.

## Task 2: Build the schema compiler and synthetic evaluation fixtures

**Dependencies:** 1. **Files:** `src/docjson/schema.py`, `evals/generate.py`, `evals/schemas/`, `evals/manifests/`, `evals/truth/`, `tests/unit/test_schema.py`, `tests/contract/test_fixtures.py`, `docs/schema-support.md`.

**Consumes:** `Limits`, `ExtractionPolicy`. **Produces:** `compile_schema(...) -> CompiledSchema`, versioned fixture manifest and expected JSON/evidence.

- [ ] Write schema tests for nullable/required combinations, nested object and array scope, local acyclic references, 100 vs 101 leaves, depth 5 vs 6, and arrays requiring `maxItems <= 1000`.
- [ ] Assert remote/recursive refs, unsupported combinations, unknown assertions, and prohibited regex return diagnostics at the exact failing schema pointer without network access.
- [ ] Implement strict subset compilation, effective-policy intersection, and enabled date/date-time validation. Never insert schema defaults as extracted facts.
- [ ] Create invoice, shipping, and packing schemas. Generate 60 fictional source documents and three recognition variants each, as specified in the design; establish truth before rendering. Use a PDF-generation library with verified redistribution terms.
- [ ] Keep source/template variants in one split; hold out layouts and field wording. Add long descriptions, >19 rows, missing fields, duplicated amounts and intentional conflicts.
- [ ] Run `uv run pytest tests/unit/test_schema.py tests/contract/test_fixtures.py -v`; require valid expected payloads, consistent geometry transforms, deterministic manifests and no split leakage. Commit schemas/generator/manifests and the permitted fixture assets.

## Task 3: Implement recognition and document provenance

**Dependencies:** 1-2. **Files:** `src/docjson/recognition.py`, `tests/integration/test_recognition.py`, `tests/security/test_pdf_limits.py`.

**Produces:** `recognize(...) -> DocumentIR` with complete page coverage and token/box mappings.

- [ ] Write fixtures/tests for native, image-only, rotated, broken-text, and native-header/scanned-table PDFs. Assert every source token maps to the correct page; mixed pages invoke OCR for uncovered regions.
- [ ] Implement native inspection with pdfplumber and bounded rendering with pypdfium2. Serialize PDFium calls per process and isolate untrusted parsing from the API.
- [ ] Integrate local Docling/RapidOCR; explicitly configure model paths, language, and remote features. Reconcile duplicate OCR/native text and retain layout/table artifacts.
- [ ] Implement input/decoded-pixel/page-count/time limits. Reject encrypted and concatenated logical documents according to the design; uncertain segmentation goes to review.
- [ ] Run `uv run pytest tests/integration/test_recognition.py tests/security/test_pdf_limits.py -v`; require no silent page omission, correct normalized coordinates and time/resource-bound termination.
- [ ] Save stage measurements and inspect generated page overlays manually. Ask the user to perform browser UI checks; do not control a browser without permission. Commit recognition and provenance.

## Task 4: Implement the bounded GLiNER2 candidate adapter

**Dependencies:** 1-3. **Files:** `src/docjson/gliner.py`, `tests/unit/test_chunk_mapping.py`, `tests/integration/test_gliner_adapter.py`.

**Produces:** `extract_candidates(...) -> list[Candidate]`; record scope may be empty for scalar-only fixtures until Task 6.

- [ ] Write offset mapping tests containing Unicode, repeated identical values, chunk overlap and artificial schema/header text. Assert every returned source slice matches the candidate text and artificial text cannot be evidence.
- [ ] Implement leaf-description translation and bounded row/section windows with global source mappings. Reuse one warm local model per worker; preserve scores/revisions without presenting scores as probabilities.
- [ ] Add field-group batching with a measured encoded-token budget. Refuse or split over-budget inputs; never pass a configured truncation as complete coverage.
- [ ] Test the eight-word span cap and 0-19 record cap of the chosen checkpoints. Route long fields to complete-cell/block assembly or abstention, and never merge records by equal text alone.
- [ ] Run `uv run pytest tests/unit/test_chunk_mapping.py tests/integration/test_gliner_adapter.py -v`; require evidence correctness and explicit coverage/error accounting. Log accuracy failures as benchmark outcomes instead of lowering correctness assertions to match model behavior.
- [ ] Commit the adapter with its exact API/version contract documented.

## Task 5: Validate values and deliver the scalar vertical slice

**Dependencies:** 1-4. **Files:** `src/docjson/validation.py`, `src/docjson/pipeline.py`, `src/docjson/cli.py`, `tests/unit/test_validation.py`, `tests/integration/test_scalar_pipeline.py`.

**Produces:** `validate_and_build(...) -> ExtractionOutcome`, `run_pipeline(...)`, CLI `docjson extract --pdf ... --schema ... --out ... --evidence ...`.

- [ ] Write tests asserting subtotal never substitutes for grand total, buyer never substitutes for supplier, leading zeros survive, ambiguous dates/currencies are unresolved, and Decimal round-trips preserve value.
- [ ] Assert an empty model response remains `unresolved`; only complete readable coverage plus explicit absence evidence or an approved calibrated absence policy can yield `not_found`. Unknown schema fields without calibrated absence handling require review on no-match.
- [ ] Assert accepted-absent nullable fields become null; required non-nullable absence blocks publication; ambiguous nullable values require review unless partial policy allows it; unknown arrays never become `[]`.
- [ ] Test parent-object assembly: a present parent materializes children, an accepted-absent nullable parent becomes null, an optional non-nullable absent parent is omitted, and an absent required non-nullable parent requires review. Never materialize all-null children to conceal parent absence.
- [ ] Implement source verification, whitelisted normalization, configurable business rules, calibrated acceptance/margin policy, and final original-schema validation. Recover long values only through explicit complete-block/cell boundaries and assembly evidence.
- [ ] Enforce generation/calculation/unit-conversion permissions in orchestration. Tests use a forbidden-provider spy and require zero calls when disabled.
- [ ] Run `uv run pytest tests/unit/test_validation.py tests/integration/test_scalar_pipeline.py -v`, then process the native and scanned invoice fixture through the CLI. Require schema-valid outputs or explicit review, source evidence for every accepted value, and a categorized error report.
- [ ] Commit the first working vertical slice. It is a pilot capability, not yet an enterprise-ready service.

## Task 6: Add complete repeated records and logistics schemas

**Dependencies:** 3-5. **Files:** `src/docjson/tables.py`, `tests/integration/test_tables.py`, `evals/schemas/packing-list.json`, `evals/schemas/shipping-document.json`.

**Produces:** `associate_records(...) -> RecordSet`; concrete output pointers for each row/cell.

- [ ] Write table tests with 25+ rows, repeated SKUs, equal amounts, wrapped descriptions, blank cells, repeated headers and cross-page continuation. Expected record order and count must match ground truth exactly.
- [ ] Implement table/column mapping, row-first extraction, continuation resolution and role-aware logistics fields. Distinguish gross/net weight and package/unit quantities.
- [ ] Check tables against all processed pages; crossing maxItems, uncertain row joins, or clipped continuation produces review, never a complete-looking prefix of rows.
- [ ] Run `uv run pytest tests/integration/test_tables.py -v`; require cell provenance, complete row membership, no duplicate rows from overlapping chunks, and review on unresolved completeness.
- [ ] Run all three document-family fixtures through the CLI; record header and table metrics separately. Commit repeated-record support.

## Task 7: Calibrate and select the baseline

**Dependencies:** 2-6. **Files:** `evals/runner.py`, `evals/metrics.py`, `evals/reports/`, `docs/decisions/extractor-selection.md`, `tests/unit/test_eval_metrics.py`.

**Produces:** `evaluate(manifest_path: Path, pipeline_config: Path, output_dir: Path) -> Path` returning the report path; versioned thresholds and release recommendations.

- [ ] Test the scorer using intentionally wrong/swapped/duplicated rows and missing values. Assert duplicate-SKU records remain distinct and absent-field false accepts are counted.
- [ ] Implement exact-match/precision/recall, evidence and row metrics, document coverage/review rate, latency/resource measurements, and clustered confidence intervals. Save raw decisions for error analysis under approved retention.
- [ ] Run A-D from the design on identical splits. Tune thresholds only on calibration; freeze them before held-out evaluation. Add OCR/cross-encoder/VLM challengers only for diagnosed weaknesses.
- [ ] Run `uv run pytest tests/unit/test_eval_metrics.py -v` and `uv run python -m evals.runner --manifest evals/manifests/heldout.json --config deploy/pipeline.cpu.json --out evals/reports/cpu-baseline`. Create the referenced pipeline configuration here with frozen artifact IDs, thread limits, time budgets and thresholds.
- [ ] Publish accuracy/cost/coverage tradeoffs and decide whether to retain base, use large/boundary, fine-tune, or stop. Synthetic results are never labeled production accuracy. Commit the report and decision.

## Task 8: Add durable asynchronous API, storage and worker recovery

**Dependencies:** 5-7. **Files:** `src/docjson/api.py`, `src/docjson/jobs.py`, `src/docjson/storage.py`, `src/docjson/persistence.py`, `migrations/`, `tests/contract/test_api.py`, `tests/integration/test_recovery.py`.

**Interfaces:** `submit_job(request: JobRequest, idempotency_key: str) -> str`; `claim_job(worker_id: str, now: datetime) -> JobLease | None`; `heartbeat(lease: JobLease) -> bool`; `complete_job(lease: JobLease, outcome: ExtractionOutcome) -> bool`. Artifact store: `put(tenant_id: str, source: BinaryIO, media_type: str) -> ArtifactRef`, `open(ref: ArtifactRef) -> BinaryIO`, `delete(ref: ArtifactRef) -> None`.

- [ ] Write contract tests for multipart PDF/schema/options, status/result/evidence endpoints, every documented error code, and pure payload JSON without added metadata keys.
- [ ] Implement durable artifact-first acceptance, request fingerprints and tenant-scoped idempotency. Same key/body returns same job; changed body returns 409. Add orphan-upload cleanup.
- [ ] Implement SQLite single-worker persistence and PostgreSQL lease claiming, short transactions, heartbeats, fencing, stage checkpoints, retries and terminal states. Add tenant fairness through per-tenant active-job caps before claims.
- [ ] Inject worker death before/after artifact write and before/after final commit. Assert recovery produces at most one published revision and no accepted-job loss.
- [ ] Race cancellation/deletion against completion and an expired worker against its replacement. Assert stale attempts cannot publish or recreate deleted data.
- [ ] Run `uv run pytest tests/contract/test_api.py tests/integration/test_recovery.py -v` against both supported stores. Commit the durable service.

## Task 9: Add authorization, review and operational controls

**Dependencies:** 8. **Files:** `src/docjson/review.py`, `src/docjson/review_templates/`, `src/docjson/telemetry.py`, auth module as needed, `tests/security/test_tenants.py`, `tests/integration/test_review.py`, `docs/api.md`.

**Produces:** `apply_review(job_id: str, patch: ReviewPatch) -> ExtractionOutcome`, immutable correction revisions and tenant-aware routes.

- [ ] Write cross-tenant access/cache/idempotency tests, invalid issuer/audience/expired-token tests, and per-tenant quota tests. Cover evidence and crops as well as raw PDFs.
- [ ] Implement OIDC/JWT verification, role checks for reviewers, safe service-key pilot mode, quotas, and redacted audit/metrics. Unauthorized IDs return 404.
- [ ] Implement the minimal review queue/page-crop form and reviewed-result validation. Concurrent edits with a stale expected revision return 409; edits cannot bypass schema/business checks.
- [ ] Add retention sweeps and legal-hold controls, scratch cleanup, read-after-delete behavior, and seven-day idempotency tombstones. Default payload retention is 30 days, configurable by deployment.
- [ ] Run `uv run pytest tests/security/test_tenants.py tests/integration/test_review.py -v`; require no sensitive values in default logs and complete reviewer audit history. Request human UI inspection for the review screen. Commit controls.

## Task 10: Package the standalone and production deployments

**Dependencies:** 1, 8-9. **Files:** `deploy/Dockerfile`, `deploy/compose.yaml`, `deploy/entrypoint.sh`, `tests/deployment/test_offline.py`, `tests/deployment/test_restart.py`, `docs/deployment.md`, `docs/operations.md`.

**Produces:** Non-root CPU image, one-container appliance profile, multi-service Compose profile, migration/recovery procedures and release bundle.

- [ ] Write deployment tests for empty vs complete model mounts, cold start with egress blocked, health/readiness, and container replacement while a job is running.
- [ ] Build pinned image dependencies and import the approved models. Run the standalone profile with SQLite and persistent data; run Compose with API/worker/PostgreSQL and explicit artifact/model mounts.
- [ ] Configure resource limits, restricted parser mounts, local scratch, no network for parsing/inference, and internal-only database access. Exercise TLS/identity integration in the production test environment.
- [ ] Run `docker compose -f deploy/compose.yaml config`, build the CPU image, then `uv run pytest tests/deployment -v` using the built image. Test restart recovery without an external network or model registry.
- [ ] Produce image/model SBOMs, license notices and vulnerability reports. Resolve required artifacts, exploitable critical issues and model-loading concerns before release.
- [ ] Document install, upgrades, migration rollback strategy, model rollback, data retention, backup and restore. Commit deployment materials.

## Task 11: Qualify production behavior on real documents

**Dependencies:** 7-10; authorized representative data and domain reviewers. **Files:** `docs/decisions/production-readiness.md`, `docs/runbooks/`, approved private evaluation manifests, capacity/load scripts.

- [ ] Collect and label representative real documents; separate supplier/template/time splits and adjudicate critical values/row boundaries. Record sample rights and keep private files outside public Git.
- [ ] Run the frozen quality evaluation and show confidence intervals per family. Confirm proposed precision/recall/association/coverage targets with the business owner before relying on them for acceptance.
- [ ] Load-test the reference host at steady peak, bursts, one worker failure and database/storage interruption. Measure p95/p99 by page/schema/table size; size workers from observed service rates.
- [ ] Execute an isolated restore drill of consistent database and artifact backups; measure proposed RPO 15 minutes/RTO four hours and document failures. Verify encrypted storage, identity, audit, deletion and tenant boundaries.
- [ ] Complete package/model license and security review for the actual images. Sign release artifacts and record rollback versions.
- [ ] Run a limited shadow pilot, audit accepted outputs, classify every severe false accept, and launch only when business and engineering gates pass. Commit the readiness report without claiming synthetic performance as business validation.

## Conditional extensions

- **GPU acceleration:** after CPU profiling, create `Dockerfile.gpu` and `compose.gpu.yaml`; verify host runtime compatibility, memory and accuracy against the same golden set before routing jobs.
- **Local VLM fallback:** separate adapter, license/runtime review, explicit policy gating, grounded candidates, strict resource budget and no tools/network. Compare quality at matched coverage and include review labor. Do not enable by default.
- **Fine-tuning:** only after error analysis supports it. Use approved training labels, hard negatives, source/template holdouts, frozen evaluation and rollbackable model versions.
- **Webhooks:** registered endpoints, signing, retry/outbox, deduplication, SSRF tests and tenant controls; polling remains supported.
- **EDI:** partner contract and transport adapter call the same submit/result API. Receipt acknowledgements and extraction outcomes are distinct. Implement after a named partner's requirements are known.
- **Multi-node HA/object storage:** add an approved S3-compatible artifact implementation and distributed storage/database deployment; verify restore and fencing before advertising availability objectives.

## Completion evidence

The implementation is complete only when the release includes code and locked dependencies, immutable model bundle, schema contract/examples, reproducible labeled evaluation, evidence and review workflows, CPU Docker deployment, crash/security/offline tests, operational runbooks, and a signed production-readiness decision based on real documents. GPU, VLM, and EDI remain optional extensions, not hidden dependencies of the CPU service.
