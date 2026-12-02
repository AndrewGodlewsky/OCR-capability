# Best-effort extraction implementation plan

> For agentic workers: execute task-by-task; read the linked spec. Preserve the ledger below across compaction.

**Goal:** Return caller-shaped candidate JSON with explicit per-field scores, alternatives and uncertainty.
**Architecture:** New contract/projection module and isolated best-effort orchestrator reuse the strict extractor and optional GLiNER2. API/CLI/UI expose a separate mode.
**Tech stack:** Existing Python3.12/FastAPI/JSONSchema/Pillow/GLiNER2; no new dependencies.
**Spec:** [design](../specs/2026-12-02-best-effort-design.md).

## Constraints and review focus

Offline CPU runtime; no invented probability or sample-value copying; every chosen scalar has verified source offsets; preserve schema assertion failures; preserve row order and flag unknown table completeness. Rootobject/depth5/100leaves remain bounded. Missing values and unavailable scores remain null. Raw model scores across different providers are not comparable. Original benchmark manifest/code hash must not be rewritten.

### Task1: Contract and projection
- [x] Write failing tests in tests/test_best_effort.py for templates, nested paths, missing/false/zero, score selection, conflicts, invalid spans/assertions, array shape.
- [x] Implement src/docjson/best_effort.py functions request_schema(schema=None,template=None), assemble(baseline,schema,suggestions=None), run_best_effort(document,schema,model_dir=None).
- [x] Targeted tests pass; commit.

### Task2: Isolated HTTP/CLI and images
- [x] Add failing API/CLI/image tests.
- [x] Extend worker.run_isolated with optional best_effort/model_dir flags; existing callers unchanged. Add POST/v1/extract-best-effort (document, schema OR template, use_model) and docjson best-effort command.
- [x] Limit image decode inside worker, support PNG/JPEG with EXIF orientation. Preserve input checksum; verify pixel/frame/byte limits.
- [x] Add UI mode/input selectors and field-metadata display/download. Retain strict accepted download separation and invalidate inputs.
- [x] Run targeted/integration/UI tests; commit.

### Task3: Evidence, review and handoff
- [x] Demonstrate real local model, PDF and image requests; evaluate new contract and score thresholds on previously observed public results without editing frozen gold. Record code/inputs and limits.
- [x] Update API, deployment, management, intent/architecture/decisions/agent pointers. Explain dynamic shape limits and raw-score threshold semantics.
- [x] Full tests, lint, offline Docker and HTTP smoke. Fresh independent code review; fix material findings with regression tests.
- [x] Commit/push main, confirm clean local/remote HEAD and successful CI.

## Ledger

Design choice: use separate best-effort endpoint; source-defined array structure remains unverified. Cost: caller must distinguish candidate data from approved payload.
Design choice: no fabricated numerical confidence for heuristic fields. Cost: consumers must treat null scores as unknown rather than applying one universal threshold.
Design choice: retain bounded schema subset rather than claim arbitrary JSON Schema semantics. Cost: unsupported shapes need a future parser/model extension.

Task1 complete: 11 projection/contract cases passed after missing-module failures. Task2 core complete: 24 combined API/projection/integration tests passed; 3 Node handlers passed including best-effort template mode and stale-result invalidation. A test fixture used snake_case for the expected camelCase source key; corrected the assertion, retaining dynamic snake_case output. UI test exposed a local upload variable shadowing DOM document; renamed it and all handlers pass.
Ruling: integrate Tasks1/2 before the first feature commit because they form one usable API/CLI/UI surface; preserve prior main authorization. No new runtime dependency.

Final review: fresh independent reviewer found five material groups: conflicting label loss, cross-role shared spans, overlapping-window score loss, asynchronous input replacement, and image conversion size/lifecycle failures. Each reproduced in focused failing tests before fixes. Final fixes: opt-in raw-label collection; shared-span ambiguity peers; maximum score per overlap; pending-load/input-version guards; direct image OCR without intermediate files. All 80 Python tests pass; five Node tests pass. Offline baseline Docker 79 passed / one optional-model skip.
Ruling: proposal floor disclosure, physical-order ties and missing-array status affect caller interpretation, so treated as contract correctness and resolved in the same fix pass. Hard timeout semantics clarified rather than promising partial recovery after process death. No deferred material findings.
Ruling: saved-output threshold replay cannot recover alternatives/scores discarded by the previous adapter; explicitly label it a descriptive replay. A fresh runtime demonstration verifies the new contract separately. Cost: replay numbers are not an end-to-end estimate for the revised adapter.

Task3 verification complete: actual HTTP/template/model/image and strict regression passed; offline CPU model run passed; 80 Windows tests, 79 offline Docker plus 1 model skip, 5 Node tests. Documentation, replay and calibration issue complete. Commit/push and remote CI are checked at final handoff.
