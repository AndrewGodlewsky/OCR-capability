# Field confidence spike implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Build and benchmark a local NuExtract3 extraction and field-confidence experiment against preserved historical outcomes.

**Architecture:** Independent Python project and contained llama.cpp worker. Source-backed field signals feed a small classifier calibrated on disjoint fictional groups; targeted image re-reading is a separate arm. Shared truth/scoring remains immutable, with documented vendored contracts where needed.

**Tech Stack:** Python 3.12, uv, jsonschema, PDFium, pdfplumber, Tesseract, scikit-learn, NuExtract3 Q8/BF16 projector, CUDA/CPU llama.cpp, Docker.

**Spec:** [Approved direction and implementation choices](../specs/2026-12-03-field-confidence-spike.md).

## Global constraints

- No hosted inference, runtime downloads, external schema references or secret-bearing worker environments.
- All output remains review-required; approval payload is null and completeness is explicit.
- Preserve frozen truth, historical results, equal physical rows and source locations.
- Train/calibration/test groups are disjoint; public transfer is development evidence.
- GPU profile: RTX 5080, four CPUs, 10 GiB RAM, 600-second document deadline. CPU is separately identified.
- Main commits/pushes are authorized; no force pushes or user-data cleanup.

## Review focus

- Schema conversion must not omit constraints or invent missing/null values; tests in task 1.
- Crop coordinates, duplicate source text and repeated physical rows must not create false evidence; tests in task 2.
- Truncation, long packets and timeout cleanup must retain failure status and denominators; tests in tasks 2 and 4.
- Calibration leakage through variants, labels, identities or threshold selection must fail; tests in task 3.
- GPU drivers, engine defaults and missing models must not bypass offline containment; tests/audits in tasks 1 and 4.

## Task 1: admitted runtime and contract

Files: `spikes/field-confidence/{README.md,AGENTS.md,pyproject.toml,uv.lock,Dockerfile,spike.json,VENDORED.md,trusted-assets.json}`, `spike3/{schema.py,assets.py,provision.py,container_runtime.py,engine.py,cli.py}`, `tests/test_contract.py`, `tests/test_runtime.py`.

- [x] Write and observe failing tests for duplicate/nonfinite JSON, schema references/unsupported assertions, missing/tampered assets, local Docker endpoints, bounded requests and cleanup.
- [x] Vendor unchanged schema/scorer contracts with source hashes; implement explicit setup-only verified downloads and independent CPU/GPU images.
- [x] Implement `extract` CLI with fresh output directories and immutable image IDs. Validate source/model/runtime inventory before inference.
- [x] Run unit tests and real offline text/image smoke; retain failures and fix only proven defects before continuing.
- [x] Commit runtime foundation and record actual engine/GPU behavior.

## Task 2: source checks and bounded re-reading

Files: `spike3/{document.py,extraction.py,verification.py,worker.py}`, `tests/test_document.py`, `tests/test_extraction.py`, `tests/test_verification.py`.

- [x] Write failing tests for image transforms, source ambiguity, scalar conflict, duplicate ordered rows, output truncation and all-page coverage.
- [x] Implement `read_document(path)`, `extract_document(document,schema,engine)`, `verify_fields(data,schema,document)` with independent source words/boxes and per-path features.
- [x] Add bounded visual re-reading selected without labels; retain before/after candidates and costs.
- [x] Run fictional full-schema model tests under containment, including repeated rows and absent values.
- [x] Commit extraction/checks and ledger the observations.

## Task 3: calibrated confidence experiment

Files: `spike3/{corpus.py,confidence.py,evaluation.py}`, `tests/test_confidence.py`, `tests/test_evaluation.py`, `bench/field-confidence/` manifests.

- [x] Write failing tests for group overlap, one-class data, feature/label separation, unsupported inference, null precision and test-independent thresholds.
- [x] Generate frozen fictional documents/truth with preassigned train/calibration/test groups; hash inputs and related variants.
- [x] Implement local logistic regression, disjoint sigmoid calibration, JSON parameter artifacts, per-field applicability and null production probability outside validated scope.
- [x] Implement exact historical scorer parity, confidence reliability/coverage reporting and separate correction versus filtering metrics.
- [x] Run tests; commit the experiment harness before collecting final results.

## Task 4: comparable measurement and privacy

Files: `spike3/{benchmark.py,audit.py}`, `tests/test_benchmark.py`, `tests/test_audit.py`, new reports under `docs/benchmarks/` and `docs/security/`.

- [x] Freeze extraction/re-reading/features/budgets before all-case execution. Verify exact frozen inputs and image source inventories.
- [x] Run all 24 originals plus ten variants, recording errors/timeouts; run disjoint fictional confidence groups and targeted-reread comparison.
- [x] Run real-model native-call audit with negative network/model tests under the actual GPU image; perform separate CPU portability smoke.
- [x] Reproduce metrics from saved observations; verify labels and historical reports unchanged. Commit evidence and limitations.

## Task 5: handoff, presentation and independent review

Files: `intent.md`, `decisions.md`, `architecture.md`, `AGENTS.md`, `docs/{management-brief.md,roadmap.md,spike3-comparison.md}`, diagram/presentation artifacts, spike manifest and CI.

- [x] Update runbook, agent handoff, architecture, decisions and management comparison; distinguish measured capabilities from unfinished enterprise gates.
- [x] Run spike tests/lint/offline commands and root checks; add honest CI registration without calling a model skip an inference pass.
- [x] Fresh-context whole-change review; reproduce/fix important findings with regression tests. Verify final source inventories if runtime changes.
Publication check: commit/push main, confirm remote HEAD and final CI, and report the exact revision with measured outcomes and limits at delivery. This check follows the committed evidence snapshot.

## Execution ledger

- Start: main `17c2dbc134d8a08232a24362dbb34c677325a023`, clean workspace; owner approved implementation.
- Ruling: use Q8 GGUF on the observed 16 GB GPU, with CPU portability mode, rather than assuming a 24 GB/BF16 host. Cost: published BF16 benchmark numbers are not directly transferable.
- Ruling: use independent native/Tesseract evidence in this first confidence experiment; defer PaddleOCR to a controlled reader challenger. Cost: weak OCR can limit grounded coverage even when the visual extractor is right.
- Ruling: synthetic disjoint-group calibration demonstrates the method; public corpus transfer remains explicitly unvalidated for production probabilities. Cost: real supplier labels are still needed before consumers can rely on acceptance thresholds.
- Progress: 39 local regression/unit tests pass, including schema admission, duplicate JSON, source ambiguity, repeated rows, reread regressions, group leakage, unavailable calibration and exact network allowlists. The 48-document corpus regenerates byte-identically in a second directory. Real inference and final aggregate results remain pending.
- Build evidence: first CUDA build failed at final linking because the build container has no host driver library. Link against the CUDA toolkit's build-only driver stub with an explicit linker search path; never ship that stub as the runtime driver. A separate CPU engine builds successfully without CUDA linkage.
- Ruling: full-page field-specific rereading is the bounded first arm; defer crop zooming. Cost: it may not repair small-print errors, which the report must expose. Corrected proposals are scored, but disagreements stay withheld from grounded output.
- Ruling: preserve separate A and C document executions so a reread timeout cannot erase a completed A result. Calibrate A's frozen candidates; do not reuse that calibrator as a validated probability for C's changed distribution.
- Ruling: retain the existing registry convention (planned status while uniform operations remain incomplete) and add a clearly named model-free CI job. Local real-model evidence is separate; a model-free CI pass cannot be described as an inference pass.
- Smoke evidence: CPU extracted all 17 fictional invoice values in 175.9 seconds, with one quantity withheld by source ambiguity. The GPU's initial proposal was also exact, but index-only table rereading introduced three regressions. Preserve `artifacts/spike3/smoke-gpu-v1` and exclude array fields from the reread arm until physical-row association is available. A regression test now rejects index-only row rereading; this is an admission correction before full benchmark freeze, not a change to public labels.
- Ruling: explicitly stage verified public weights into a new local Docker volume to avoid repeatedly mapping multi-gigabyte files across the Windows filesystem boundary. The model volume is read-only during extraction and all bytes are verified each job. Setup copies no documents and uses no network. Record this storage profile in benchmark provenance; initial bind-mounted smoke latency is not directly comparable.
- Independent whole-change review found three substantive issues. Fix pass: (1) confidence-filtered grounded candidates now receive the unchanged extraction scorer, retaining failed cases and separate original/variant denominators; (2) confidence signatures now bind the immutable host-resolved image plus engine/OCR/Debian inventory hashes; (3) projection honors the admitted array maxItems instead of silently applying an unrelated 200-row cap. Each reproduction failed before its fix; 44 tests pass after the pass. No additional runtime/privacy issue was found in static review.
- Ruling: keep pre-review v1 observations and restart the final comparison under v2 after rebuilding and verifying the corrected source/runtime identities. Do not relabel an old image's result as execution of the corrected code.
- Reproducibility evidence: regenerating fictional data on Linux changed all 24 raster-PDF byte hashes and used different JSON newlines. Preserve the original Windows PDF bytes in a 613 KB fictional-only archive; a standard-library materializer reconstructs exact files and validates every PDF/schema/truth hash. Windows tests and an offline Linux restore both pass. Generator variations are new inputs, not replacements for frozen fixtures.

- Final A: all 34 attempts completed. Original proposals 471/486 correct, 18/24 exact documents; grounded 272/486 correct of 280 returned. Ten variants remain a separate correlated cohort.
- Final B: all 48 fictional documents completed with exact proposals. Training 426 correct/zero wrong; calibration 213/zero wrong; test 213/zero wrong. The fitting gate returned unavailable. This is a completed negative calibration-data finding, not a fitted probability model.
- Final C: all 34 attempts completed; 93 scalar rereads changed five values, all regressions and zero fixes. Keep rereading optional/off by default. Original proposals 468/486; variants 189/199.
- Saved-output verification rechecked all 116 raw-result hashes, per-case scores, correction counts, aggregates and final source inventory exactly. Historical layout-semantic report hash is unchanged.

- Final local verification: 45 spike tests passed locally and offline, 12 shared Python tests and 14 Node checks passed, three manifests validated, lint/format passed. Real GPU audit replay and artificial balanced fitting audit passed; CPU smoke was exact on 17 values in 120.2 seconds. Eight slides and diagram 08 passed offline rendering/text-fit/geometry/local-resource checks with documented upstream checker exceptions.

- The separate CPU native audit also passed real inference/rereading, parameter inference, missing-assets denial and both fitting stages with zero forbidden initiation calls; both protocol-family probes were blocked and cleanup confirmed.
