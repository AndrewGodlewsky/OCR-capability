# First build of the layout and semantic spike

December 2, 2026. **A limited local batch path now works; the full spike plan is not complete.** [Run instructions](../spikes/layout-semantic/README.md), [compact results](spike2-first-build-results.json), [task plan](superpowers/plans/2026-12-02-layout-semantic-spike.md).

## What is working

The caller supplies a one-page PDF and a schema with at most 25 top-level string fields. A separate Docling container reads the document, then NuExtract 2B maps its text into the caller's field names. Projection checks JSON syntax, original schema assertions/formats and exact unique text spans. Missing values, duplicate/ambiguous spans and invalid model output stay unresolved. Every result requires review, with null approval payload and unknown confidence.

Models and dependencies are isolated from baseline. Selected files are checked against a committed manifest before document parsing. The CPU engine is pinned llama.cpp; Docling uses explicit English Tesseract OCR, Heron layout and accurate TableFormer V1. A separate two-image Qwen control verifies that its selected decoder/projector pair consumes different images. It is not the planned grounded image-extraction arm.

## What the runs showed

These are individual engineering observations on fictional, already-seen fixtures. Some runs overlapped other development work. They are not an accuracy benchmark, a latency distribution, or evidence about new suppliers.

| Check | Observed outcome |
|---|---|
| First native invoice, prompt v0 | Completed in 57.3 seconds, but the model copied description-shaped objects. No field was projected. Failed attempt retained. |
| Same recognized text, prompt v1 | Invoice number, supplier and currency correct; absent purchase order null. This fixed-text semantic diagnostic isolates the prompt change. |
| Scanned invoice, v1, four cores/4 GiB | Three printed requested fields correct, absent purchase order null. 60.1 seconds end to end; semantic container peak about 3.37 GB. |
| Mixed invoice, final v1, four cores/4 GiB | Same four outcomes. 49.5 seconds end to end; semantic container peak about 2.82 GB. |
| Native header plus raster table fixture | Header and both identical item rows readable, but **zero structured tables detected**. Coverage/completeness stays unverified. |
| Qwen image-use control, four cores/6 GiB | Both different invoice numbers read correctly; **0/2 plain-JSON responses**, because both were wrapped in Markdown fences. About 42.1 seconds for initialization and both calls; peak about 3.99 GB. No silent wrapper repair. |

The prompt correction moves field meanings outside the document-context section. Both v0 and v1 have distinct prompt hashes and recorded observations. This is development, not tuning on a blind holdout. A correct string and valid JSON still do not establish correct party association or complete tables.

## Containment evidence

The supported runner selects a local Docker socket/named pipe and rejects network Docker endpoints. Each workload has no external network interface, no published port, read-only mounts/root filesystem, UID 10001, zero capabilities, no swap/core dumps and bounded CPU, memory, processes and temporary storage. The internal model endpoint is fixed to unpublished loopback. An owned-container deadline kills descendants and confirms cleanup.

The first native-call audit found two blocked DNS attempts. Native stack tracing identified Tesseract version reporting → libcurl → LDAP → lookup of the container's own hostname. Mapping a fixed hostname to local loopback removed those attempts. The final audited fictional Docling workload and NuExtract scalar workload each completed with **zero observed forbidden initiation calls**; their deliberate external probes failed with `ENETUNREACH`. NuExtract made 59 permitted internal loopback connections, including readiness polling. Source hashes inside both runtime and audit images matched the working tree. [Exact receipts](security/layout-semantic-first-build.json).

This is a focused batch audit, not the earlier baseline service certification, a full host/browser audit, an exhaustive native-library proof, or a Qwen workload audit. Sensitive deployment approval, broader adversarial input coverage and any interactive service remain pending. Setup downloads public assets; runtime documents are not sent to hosted inference.

## Verification and decisions

Local checks passed: 62 new-spike tests, including four real-container boundary/cleanup tests; 58 Linux offline unit tests (four integration tests deliberately excluded there); lint/format; 90 baseline tests including its real GLiNER test; five repository-runner tests; ten Node UI/presentation tests. Baseline files/dependencies and frozen labels were preserved. The independent review's format, malformed-JSON and runtime-limit findings have regression tests and fixes. CI separately tests the foundation while keeping the full experiment out of the implemented-spike matrix.

[Decisions D026–D028](../decisions.md) explain the limited first increment, model-card discrepancy, prompt change and native DNS fix. [Asset admission evidence](research/spike2-asset-admission.md) and [native inventories](models/spike2/README.md) record the exact selected artifacts and measured build. No browser/manual UI check was performed; this increment has no UI.

## Next implementation gates

1. Finish parser evidence contracts: native/OCR provenance, page transforms, mixed-region coverage and retained physical row identity.
2. Recover wrapped/repeated/headerless rows and packet scope; preserve the current raster-table failure as a regression case.
3. Expand schema mapping to nested objects, typed values and arrays with real token/chunk budgets; keep missing/conflicting values explicit.
4. Finish reduced Paddle admission and the fixed-verifier Qwen arm; compare the known 24 originals and ten variants using a versioned scorer.
5. Freeze the selected approach before acquiring/calibrating/scoring new source groups. Correctness classifiers and the proposed 90-document split remain future work.
6. Promote only a measured candidate into its own protected service/UI after new containment checks. Root Compose continues to run baseline.
