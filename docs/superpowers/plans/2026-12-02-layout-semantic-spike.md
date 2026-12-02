# Layout and Semantic Extraction Spike Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` for native implementation, or `superpowers:subagent-driven-development` when explicitly selected. Steps use checkbox (`- [ ]`) syntax for tracking. This is a proposed plan, not completed work; do not mark tasks complete from research alone.

**Goal:** Determine whether a locally contained CPU pipeline can produce useful, source-grounded caller-shaped JSON across invoices, packing lists and shipping documents, and deliver one experimentally validated path if it can.

**Architecture:** Compare structured parser + semantic mapper against direct-image extraction and narrow deterministic controls. Run challengers in isolated locked environments/images, retain raw results and failure denominators, then deliver only a measured winner through this spike's own protected experimental service, preserving the baseline for comparison.

**Tech stack:** Existing Python 3.12 coordinator/schema/benchmark code, isolated Docling and PaddleOCR/PaddleX adapters, pinned CPU llama.cpp and official NuExtract/Qwen artifacts, Docker, pytest and existing Node UI tests. Model/backend versions start from the research ledger and become actual build locks only after compatibility verification.

**Spec:** [Layout/semantic design](../specs/2026-12-02-layout-semantic-spike-design.md). [Plain-language recommendation](../../next-spike.md). Read both before implementation.

## Current implementation progress

The owner requested starting implementation. The [first-build report](../../spike2-first-build.md) records a runnable, one-page scalar-only Docling/NuExtract batch increment and a two-image Qwen control. Portions of Tasks 1/2/4/5 are present; no whole task below is marked complete. Paddle admission, full structural contracts, rows/packets, general schema mapping, comparison/calibration and service promotion remain pending. The registry stays planned, with separate foundation CI. Preserve failed v0 observations and the Tesseract native-DNS finding.

## Global constraints

- Preserve current strict/best-effort defaults and original frozen benchmarks. New experiment IDs, source/model/prompt/schema/truth/code hashes and unique output paths are mandatory.
- Inputs remain 25 MiB / 50 pages / 20 megapixels per page; schema 128 KiB / depth 5 / 100 leaves / flat-object arrays maxItems <=1000. References and unsupported schema assertions fail before model conversion.
- CPU is the first comparison. Measure current four-core 4/6-GiB fit, then a separately named four-core 16-GiB single-job profile with 128 processes, 512-MiB tmpfs, no swap/core dumps and 600-second hard wall timeout. No silent resource changes.
- Initial measured scope: one-to-five pages/up to 100 actual rows subject to budget; 8,192 total context, 2,048 output tokens/call, at most 16 calls/document, no automatic retries. At most 25 scalar leaves or 20 complete rows per initial group, split deterministically to fit 6,144 input tokens; never split a physical row or silently truncate. Model image <=1.6 MP/1600-pixel longest edge; rasterize sequentially with recorded transforms.
- Experimental responses always have `payload: null`. No model confidence number becomes a probability. No invented text offsets, coordinates, rows or inferred facts from defaults/arithmetic.
- Batch challengers use no-network containers. Interactive promotion requires fail-closed firewall bootstrap, UID 10001/all capabilities dropped and a fresh synthetic native-call/packet audit. The old image's evidence does not certify new dependencies.
- No runtime model download, hosted fallback, external URL/schema access or unreviewed model Python. Keep weight/projector/template/config/license manifests independent of downloads.
- No private PDFs, extracted text, raw traces, tokens or weights in Git/CI. No browser control without explicit user instruction. Commit/push main without force; verify exact pushed HEAD and CI before handoff.
- Keep the baseline environment intact; `uv run --project spikes/baseline --extra gliner` retains the installed optional model. Challenger dependency resolution belongs in its own project/image.

## File structure and interfaces

The following paths and commands are planned; they do not exist merely because this plan lists them.

| Files | Responsibility |
|---|---|
| `spikes/layout-semantic/README.md`, `pyproject.toml`, `environments/{docling,paddle,semantic}/`, `Dockerfile` | Reproducible isolated environments and operator commands; avoid changing the baseline lock for comparison |
| `spikes/layout-semantic/spike2/{contracts,worker}.py` | Validate JSON records and dispatch a single declared provider job; no user-supplied executable/model URL |
| `spikes/layout-semantic/spike2/parsers/{native,docling,paddle}.py` | Convert one document to the design's `StructuredDocument` JSON record |
| `spikes/layout-semantic/spike2/{scope,tables}.py` | Document selection/coverage and physical row/continuation handling |
| `spikes/layout-semantic/spike2/models/{llama,nuextract,qwen}.py` | Pinned local execution, prompt preparation, token/stop metadata and proposals |
| `spikes/layout-semantic/spike2/projection.py` | Evidence resolution, schema validation and best-effort-compatible grounded projection |
| `bench/spike2.py`, `bench/spike2_metrics.py`, `bench/spikes/layout-semantic-v1.json` | Immutable experiment runner, original business metrics plus new diagnostic measures |
| `scripts/provision_spike2.py`, `docs/models/spike2/` | Explicit setup-only downloads, independent selected-artifact and notice manifests |
| `spikes/layout-semantic/tests/`, `spikes/layout-semantic/tests/test_spike2_benchmark.py` | Candidate contract/adapter tests and lightweight benchmark integration tests |
| Later: `spikes/layout-semantic/spike2/{api,worker}.py`, `spikes/layout-semantic/static/`, `spikes/layout-semantic/compose.yaml`, spike-owned audit harness | Independent experimental service for the winning path, only after benchmark and containment gates |

Use JSON-serializable dictionaries for cross-process records; contract validation in `contracts.py` checks the required fields/types in the spec. Exact entry points:

- `validate_record(kind: str, value: dict) -> dict`: return validated record or raise `ValueError`; reject unknown record kinds.
- Parser modules: `read_document(path: Path, config: dict) -> dict` returning `StructuredDocument`.
- `scope.select(document: dict, request: dict) -> dict`: retain all page dispositions and selected/ambiguous document spans.
- `tables.reconstruct(document: dict, config: dict) -> dict`: return table records with physical identities and unresolved alternatives.
- Model modules: `propose(document: dict, request: dict, config: dict) -> dict` returning proposals plus termination/budget metadata.
- `projection.project(request: dict, document: dict, generated: dict) -> dict` returning `ExperimentResult` with null payload.
- `bench.spike2.run(manifest_path: Path, out: Path) -> dict`: refuse an existing report destination; run every declared case/arm or record its explicit failure.

The coordinator preserves the existing `request_schema`/`compile_schema` admission contract before constructing `PreparedRequest`. Reuse through an explicitly versioned shared package or documented vendored snapshot with contract tests; do not import the baseline's private source through its virtual environment or mutate its dependencies. Engine conversion never receives unchecked schema references. Field/path descriptors retain original descriptions and the original schema for final validation. Do not generate an unrelated schema dialect silently.

## Review focus

1. A native logo page containing a raster table must not lose either native fields or the table: Tasks 2/3 mixed-page tests.
2. Repeated SKU, wrapped description, repeated header and a split row across pages must remain the correct ordered physical rows: Task 3 continuity tests.
3. Two invoice/party blocks with identical amounts must not share the first matching evidence span or be merged: Tasks 3/5 scope/evidence tests.
4. Required absent fields, constrained decimals and truncated output must not be repaired into invented valid JSON: Tasks 4/5 termination and validation tests.
5. A missing projector, prompt-injection text, remote image/reference or native-library outbound attempt must not activate network fallback: Tasks 1/4/8 privacy tests.

## Tasks

### Task 1: Freeze the experiment and prove artifact/runtime feasibility

**Files:** experiment README/config/environments/Dockerfile/contracts/worker, provisioning script, selected manifests and `spikes/layout-semantic/tests/test_assets.py`.

**Consumes:** research pins/rights evidence and the design's ceilings. **Produces:** locked provider images, trusted artifact inventories and validated configuration records.

- [x] Write failing tests `test_missing_asset_fails_before_opening_document`, `test_changed_projector_or_template_rejected`, `test_unknown_provider_or_url_rejected`: no document read or network fallback may occur.
- [ ] Select exact artifact files and licenses for Docling, reduced Paddle, NuExtract2B and Qwen2B; resolve the NuExtract GGUF card's provenance discrepancy before using it. Record any candidate that cannot clear the gate. Do not silently adopt restricted alternative weights.
- [ ] Implement setup-only provisioning and separate locks. Pin full dependency/native inventories and image identities; retain notices. Attempt built-in loaders with remote code disabled. Freeze local model paths and prompt/image budgets.
- [ ] Build no-network CPU smoke images. Load a fictional one-page input under current and expanded profiles; record peak memory, initialization time, output validity and process termination. Pair correct decoder/projector artifacts; verify actual image use with two different fictional images and the same prompt. Kill the entire owned container/process tree at the deadline; test an engine that spawns a child and confirm no orphan survives.
- [ ] Run `uv run --project spikes/layout-semantic pytest spikes/layout-semantic/tests/test_assets.py -q`; require all tests passing plus actual successful smoke records for admitted candidates. Commit the manifests/configuration and measured blockers.

### Task 2: Preserve source structure with native and Docling adapters

**Files:** parser `native.py`/`docling.py`, contracts, `tests/test_structure.py` and fictional fixtures under the experiment tests. **Produces:** validated `StructuredDocument` with traceable text, cells and coverage.

- [ ] Write failing `test_native_logo_keeps_native_fields`, `test_native_header_with_raster_table_has_full_coverage`, `test_rotation_crop_round_trip`, `test_repeated_text_keeps_distinct_element_ids`: assert original page identities, valid span/coordinate transforms and no silently missing image region.
- [ ] Implement adapters to `read_document`; select explicit Docling CPU/OCR/layout/table settings and local artifacts. Preserve unmerged table cells and native provenance; never rely solely on Markdown.
- [ ] Run the tests and real native/scanned/mixed fictional integration cases inside the admitted image with networking disabled. Score required-text availability and source geometry separately from final JSON.
- [ ] Commit the adapter and its tests; preserve any failed fixture observations rather than altering fixture truth.

### Task 3: Recover logical documents and complete table rows

**Files:** `scope.py`, `tables.py`, `tests/test_scope.py`, `tests/test_rows.py`. **Consumes:** structured document/request. **Produces:** scoped document with table/coverage issues, maintaining original page/row identities.

- [ ] Write failing tests for two invoices in one packet, conflicting document IDs, caller page-range selection, a headerless continuation, a split description, identical repeated SKUs, a subtotal row and two unrelated adjacent tables. Assert ambiguous selection remains explicit; never deduplicate equal rows or count headers as items.
- [ ] Implement bounded segmentation and continuation rules. Use source sections/cell geometry; retain rejected/ambiguous joins. Track every page and requested table, including intentionally excluded/failed regions.
- [ ] Run scope/row tests and the known Parseur, Packlistly, KChain and EPA diagnostic cases without tuning their labels. Record exact row-count/order changes and unresolved cases.
- [ ] Commit only measured rules and tests. Do not claim packet selection is solved from the isolated invoice page alone.

### Task 4: Add one semantic control and one image challenger

**Files:** model adapters, `tests/test_model_contract.py`, prompt/grammar fixtures. **Consumes:** structured/scoped input and prepared request. **Produces:** raw proposals and completion metadata.

- [ ] Write failing tests for an absent required identifier, remote `$ref`, unsupported numeric grammar assertion, too-large input budget, generated extra key, incomplete JSON, token-limit termination and a PDF instruction requesting external access. Assert missing/incomplete states survive and no tools or URL fetches exist.
- [ ] Implement pinned CPU NuExtract2B Q8 text proposals first; verify model-specific typed-template formatting. Implement Qwen3-VL2B Q8 + FP16 projector image proposals. Use the frozen current recognizer from `2fc4640` as its post-generation evidence verifier; do not include that text in the image-only prompt. Count verifier cost in end-to-end measurements. Use one-shot local CLI execution where supported; document any required unpublished in-namespace server as a separate transport.
- [ ] Implement/test the spec's deterministic field/row grouping, actual-token preflight, streaming page images, 16-call limit and incomplete coverage outcomes. Tests must include a single oversized row, image tokens exhausting context, schema description exceeding budget, and a 50-page input that cannot finish. None may be silently shortened into a successful complete result.
- [ ] Separate structured-arm physical-row grouping from image-only page processing. Test that Qwen prompts contain no parser-derived row hints/text/crops; provisional image row identities are verified afterward. A truncated page table is incomplete. Any parser-assisted image experiment must have a distinct hybrid-arm ID.
- [ ] Hold recognized input fixed for the first semantic comparison. Create independently checked corrected transcription/layout for selected development cases and label those runs diagnostic-only. Compare image versus text for the same Qwen checkpoint.
- [ ] Run tests plus actual no-network inference on the fixed diagnostic panel. Preserve raw outputs, stop reasons and timing, including failures. If a model cannot handle its supported prompt/transport within budget, record the failure; do not substitute a cloud endpoint. Commit.

### Task 5: Ground proposals and preserve caller-shaped uncertainty

**Files:** `projection.py`, `tests/test_projection.py`. **Produces:** validated experimental envelope; strict acceptance unchanged.

- [ ] Write failing tests for repeated identical values in different party regions, a correct image reading absent from OCR, multiple conflicting candidates, unknown field score, decimal precision loss, missing array versus empty array, and a valid prefix of a truncated table.
- [ ] Implement `project`: resolve actual source IDs/quotes, normalize using existing permitted rules, validate with the original caller schema and preserve conflicts. Keep image-only/unmatched values in unverified alternatives; do not invent evidence. Fill only eligible grounded values in the compatibility data projection.
- [ ] Require `payload is None`, `probability_correct is None` without a fitted validated estimator, explicit container completeness and both raw/delivered scoring views. Reject model-written confidence as a calibrated probability.
- [ ] Run projection and prior contract tests. Verify arbitrary field names/nested objects within existing bounds using equivalent renamed schemas, with identical underlying facts. Commit.

### Task 6: Complete the bounded parser/model comparison

**Files:** Paddle adapter, benchmark runner/metrics/manifest, `spikes/layout-semantic/tests/test_spike2_benchmark.py`, versioned experiment reports. **Consumes:** same schemas/truth and selected mapper across parser arms.

- [ ] Write benchmark regressions: timeout/OOM/unavailable provider stays in denominator and counts as a usability deadline miss; existing report refused; changed input/template/hash aborts; raw proposals cannot replace delivered-data metrics; variants cannot count as new source groups. Add present/absent/ambiguous field, correct abstention, unresolved-null, null-versus-empty-array, inserted/reordered/duplicate-row, extra-value and exact-table fixtures using the spec's scorer definitions.
- [ ] Add reduced PP-StructureV3 with explicitly named local submodels and the compatible PaddleX lock. Use identical NuExtract mapper instructions/normalization and record image/token differences. Add native/template controls on applicable known layouts with setup effort recorded separately.
- [ ] Implement `python -m bench.spike2 --manifest bench/spikes/layout-semantic-v1.json --out artifacts/spike2/<unique>/report.json`. Keep old frozen guards intact; new manifest records its own code and artifacts. Run 24 originals and ten variants, reporting standalone/annotated/packet/derivative cohorts separately.
- [ ] Run each admitted main arm once, then targeted ablations with explicit new IDs. Repeated smoke inputs measure variance/cold versus warm cost; repeats are not independent accuracy cases. No full cross-product or unbounded tuning.
- [ ] Publish a failure breakdown and choose a winner using complete outputs, evidence, resource cost and confidentiality. A named reserve can enter only with a recorded hypothesis and the same gates. Commit all compact results, not raw source documents.

### Task 7: Freeze selection, calibrate cautiously and evaluate new groups

**Files:** new versioned case/annotation/split manifests and report; no changes to previous frozen labels. **Produces:** evidence for the proposed supervised-pilot decision.

- [ ] Acquire/annotate the design's target 90 new public originals (30 calibration /60 blind), with full requested rows and a second-reader audit before predictions. Keep publisher/supplier/layout groups disjoint and balance families. The planned run is public/fictional. A future authorized private corpus is a separately enabled local run; its sensitive source metadata, labels and results stay outside committed reports.
- [ ] Freeze winning parser/model, prompt, normalization, budgets and selection rules before blind access. Fit any experimental score mapping on calibration only; retain null probabilities if evidence is insufficient. Select thresholds there, not on holdout.
- [ ] Evaluate the optional [correctness classifier](../../research/correctness-classifier-evidence.md) after freezing the extractor. Train a small feature classifier on development predictions, calibrate on a disjoint split and compare against rules/raw-score thresholds on unseen groups. Add training sources if needed; never consume the blind set for training. Score filtering separately from reranking/re-reading, count all feature-generation costs, and report coverage at fixed precision and error capture at fixed review workload. Do not promote unsupported probabilities or use this to bypass row completeness/evidence gates.
- [ ] Run blind evaluation once. Report precision/recall/ordered rows/exact documents, per-family quality, coverage, evidence, resource cost and grouped uncertainty against all design gates. Publish failures rather than retroactively lower targets.
- [ ] Obtain manual review-time evidence if claiming labor savings; do not substitute agent review or unperformed UI automation. If sufficient independent sources or human measurements are unavailable, mark those claims unverified. Commit a bounded proceed/narrow/stop recommendation.

### Task 8: Integrate only a justified winner and repeat security verification

**Files:** `spikes/layout-semantic/compose.yaml` and its winning image target; spike-owned API/worker/static UI; regression tests and privacy harness; architecture/decisions/intent/management/verification docs and presentation sources.

- [ ] Write failing tests for the disabled-by-default experimental route, server-owned provider selection, authentication before parsing, malformed provider output, timeout cleanup and stale UI results. Define `POST /v1/extract-experimental` in this spike's own service with the same schema/template admission and null-payload best-effort envelope; do not alter baseline endpoints.
- [ ] Assemble the winner in its own self-hosted image and Compose project, with distinct image tags and a loopback port separate from baseline. Use separate local environments if required; no host Docker socket or remote model service. Provide a clearly labeled experimental UI with evidence/unknown confidence/coverage visible. Keep root Compose launching baseline.
- [ ] If a helper server is unavoidable, specify its exact in-container address/port and review the minimal policy delta before use. Test external TCP, DNS (including Docker DNS), UDP and IPv6 with a working test route; fail closed for absent rules/assets. Preserve host/browser caveats.
- [ ] Implement a spike-owned audit harness, reusing reviewed baseline methods without changing its evidence semantics, to trace the new route, child/native engines, cold startup, missing/corrupt assets, prompt-injection fixtures, malformed outputs and helper transport. Require zero observed forbidden initiation calls/drops in normal workloads and deliberate probes blocked; source/image provenance must match.
- [ ] Run applicable root/model tests, experiment tests, offline image tests, Node handlers, lint/format and actual HTTP smoke tests. Update management documentation/diagrams with measured scope; do not imply arbitrary-schema support or production certification. Commit/push main and inspect CI on the exact final HEAD.

## Completion and stop conditions

Tasks 1-6 can conclude that the approach is not viable; that is a completed experiment, not permission to fabricate a successful demonstration. Task 7 is required for any new-generalization claim. Task 8 may demonstrate an explicitly limited candidate even if pilot targets fail, but it must remain experimental and the missed gates must be prominent.

No model is promoted because it is newer, popular, produces valid JSON, or scores well on a document-transcription leaderboard. The deliverable is a measured choice, a runnable contained implementation if justified, and a clear account of where it works and fails.
