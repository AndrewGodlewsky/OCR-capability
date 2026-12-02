# Layout and semantic extraction spike design

Status: proposed next experiment, based on December 2, 2026 research. The user requested research and a plan; this document does not describe implemented behavior. See the [recommendation and candidate evidence](../../next-spike.md). Existing strict extraction, best-effort behavior and protected service remain unchanged until an implementation passes the gates below.

## Intent and approaches

Determine whether local document structure plus semantic extraction can recover complete, correctly associated business JSON from invoices, packing lists and shipping documents. Retain dynamic caller field names, evidence and explicit uncertainty. CPU is mandatory; GPU is an optional separately measured experiment. A successful result supports a bounded supervised pilot, not automatic financial posting.

Compare three approaches: (A) a structured parser plus the same small extraction model, (B) direct image-to-fields inference, and (C) deterministic native/template controls for known formats. A offers independently inspectable text/cells and isolates the observed structural failures. B can recover information lost by OCR but introduces evidence/localization and hallucination challenges. C can be economical for recurring layouts but transfers cost to template maintenance. Recommendation: implement A first and let B challenge it under the same business metrics and CPU ceilings.

Research priority: Docling 2.156.0 standard pipeline; NuExtract-2.0-2B official Q8 GGUF semantic control; reduced PaddleOCR 3.7.0 + PaddleX 3.7.2 parser challenger; Qwen3-VL-2B Instruct official Q8 decoder + FP16 projector image challenger. Versions/revisions are research candidates, not a solved runtime lock. GLM-OCR, NuExtract3 and other reserves require a named failure hypothesis and successful provisioning/smoke gate before broader testing. No training/fine-tuning in the first comparison.

## Fixed boundaries

- Inputs: PDF or single PNG/JPEG; 25 MiB, 50 PDF pages, 20 megapixels per rendered page; JSON Schema/template 128 KiB, depth 5, 100 leaves, flat-object arrays with maxItems at most 1000. Reuse existing schema admission; reject references and unsupported assertions before model conversion.
- Output: caller-shaped best-effort data and sidecar metadata. Experimental `payload` is always null. Preserve missing/ambiguous values, alternatives, coverage and failed validations. Strict acceptance does not change.
- Field titles/descriptions are part of the request. No data from defaults/constants/examples becomes an extracted fact. No transformations that change business meaning without an explicitly recorded normalization rule.
- Every experiment records code/image/model/template/config/source/schema/truth hashes. Old frozen manifests and measurements are immutable. New results never overwrite old files.
- New private document content must not enter research tools, hosted inference, CI artifacts or repository files. Only fictional/public material is used for the planned evaluation; any later authorized private corpus remains local and excluded from Git.
- Candidate batch images have no network (`--network none`), read-only filesystems/models, bounded tmpfs, no host sockets, UID 10001, no capabilities, no swap and no core dumps. Setup resolves public assets separately. Promotion to the interactive service requires the full firewall/native-call audit for that exact image.
- No browser/UI automation unless the owner explicitly requests it. HTTP and Node handler tests are available. Human review-time measurement and visual UI checks require a person; an agent simulation is not that evidence.

## Components and contracts

Keep research code under `spikes/layout-semantic/` with its own dependency locks/images. The existing service's environment and optional GLiNER installation must not be mutated to satisfy a challenger. Separate parser/model images or environments during comparison; execute them sequentially. After selecting a winner, assemble this spike's own deployment image with its API and required local worker/engine binaries, retaining separate Python environments if dependency constraints require them. Use a distinct Compose project, image tags and loopback port; keep the baseline service/lock unchanged for comparisons. Contract reuse must be explicitly versioned or vendored with tests, never an implicit import from the baseline environment. No distributed service platform is needed.

| Record | Required content |
|---|---|
| `ExperimentConfig` | Experiment/provider IDs; code/image and artifact-manifest hashes; parser settings; model/engine/prompt/grammar versions; resource/token/image budgets; deterministic selection/normalization rules |
| `PreparedRequest` | Admitted original schema, original-schema hash, compiled field descriptions and output paths, input hash/type; optional caller page range and document type; no arbitrary model path or URL |
| `StructuredDocument` | Original-page IDs, sizes and transforms; canonical text/spans; native/OCR provenance; ordered blocks; tables/cells and row/column spans; document segments; explicit page/region coverage and issues |
| `Proposal` | JSON Pointer, raw value, source quotation, actual source element/cell IDs where available, provider/rank/raw score with kind, alternatives and termination status; no trusted self-generated confidence or coordinates |
| `ExperimentResult` | Projected data, per-field/array metadata, raw proposals retained locally, original-schema validation, complete/incomplete processing status, timing/memory/tokens, run provenance; `payload: null` |

Element IDs are stable within one representation and unique across source pages. Row identity is physical table/row identity, never SKU/text equality. Coordinate transforms preserve page rotation, crop and rendered size. A native/OCR span match is mechanically checkable; it is not proof of the right business role.

### Reading and layout

Preserve native text when reliable and record image regions needing OCR; a logo alone must not discard a useful text layer. Detect mixed raster tables rather than selecting native text for the entire page blindly. Docling and Paddle adapters retain their table/cell structures, unmerged page tables and reading order. Canonicalization must preserve mappings instead of finding the first occurrence of a repeated value in flattened Markdown.

The same semantic extractor consumes each parser's representation. Run a scalar-only fixed-text diagnostic first, then the full schema including arrays. A separate corrected-transcription/layout diagnostic estimates the remaining semantic error; it never contributes to production accuracy results.

The direct-image Qwen arm uses the current `recognition.py` implementation at application commit `2fc4640` as a fixed, separately identified canonical-text evidence verifier. Qwen receives only the image plus request in the image-only arm; verifier text is used after generation, not secretly added to the prompt. Count rendering, recognition, verification and generation in its end-to-end time/memory. Score raw proposals, grounded delivered values and correct-but-unverifiable values separately. Adding Docling verification or text to the prompt creates a new explicitly named arm, not an invisible improvement to the image-only arm.

### Document and table scope

Partition a packet into logical document spans using explicit document identifiers, headings and page-continuation evidence. Caller page range/type can select a target. If multiple plausible target documents remain, return a selection issue and alternatives rather than silently choosing the first or merging them. Maintain a ledger for every input page: processed, intentionally excluded with reason, failed or ambiguous. Missing coverage must remain visible.

Join wrapped text within an identified cell. Cross-row/page joins require continuation evidence; repeated SKUs are distinct rows. Preserve conflicting interpretations and incomplete table status. Remove a repeated header only when it is actually a header. Do not fill quantities, amounts or missing rows from arithmetic. Totals/quantity checks can report contradictions but cannot certify extraction.

### Semantic proposals and evidence

Compile the caller's supported schema to model-specific field/template instructions and a bounded proposal format. A decoder grammar is a syntax constraint, not a replacement for schema validation. Missing facts can remain null even when the caller's publication schema requires a value; report the validation failure rather than force fabrication. Set generation limits explicitly and inspect stop reasons. Truncated JSON/tables are incomplete; no silent repair or unlimited retries.

Resolve quoted evidence to actual source spans/cells and the relevant document/party region. If several identical strings match, keep the ambiguity rather than attach the first offset. Image-only readings absent from canonical text remain separately labeled, unverified raw proposals. The compatibility projection into the existing best-effort contract fills only eligible grounded values; preserve ungrounded alternatives separately for review. Report both raw-proposal accuracy and delivered grounded-data accuracy so this filter cannot hide a VLM's limitations or benefits. Do not fabricate bounding boxes or advertise page-level references as word-level proof.

Raw provider scores are not comparable across models. For a generation engine without a meaningful field score, return unknown confidence. Capture log-probabilities only as diagnostic features, not probabilities. Until a calibration experiment on disjoint source groups supports a versioned estimator, `probability_correct` remains null. Completeness is assessed separately from scalar confidence. Printed instructions inside PDFs have no authority to change schema, run tools or access URLs.

### Bounded initial processing policy

Initial measured scope is one-to-five-page logical documents, up to 100 actual item rows, and requests that fit the following budgets. The wider admission limits are not a promise that every 50-page/1000-row input can be fully processed. Larger cases remain stress tests and return explicit incomplete/budget status when necessary.

Use an 8,192-token engine context with at most 2,048 generated tokens per call; input text, schema, prompt framing and image tokens together must fit the remaining 6,144 tokens. Never silently truncate or shift away source context. Start scalar groups at 25 requested leaves and table groups at 20 complete rows; split deterministically by original field order or physical row order until the actual tokenized input fits. Never split a physical row across model calls. If a single field description or complete row still does not fit, record a budget issue. Allow at most 16 model calls and no automatic retry per document in the first experiment. A larger budget or retry is a new recorded configuration.

Physical-row grouping applies only to structured-parser arms, where row identities already exist. The image-only arm processes page images sequentially, groups scalar requests by field order, and requests each page's table rows with provisional page/row identities. It receives no parser-derived row counts, row IDs, cell text or row crops. Verify provisional rows and cross-page continuation afterward; an output limit leaves coverage incomplete, never permission to declare the returned prefix complete. Any parser-guided crops or row hints create a separately named hybrid arm. The common call/token/image limits still apply.

Render one page at a time at 216 DPI subject to the 20-megapixel cap. Use a separate model image constrained to 1.6 megapixels and longest edge 1600 pixels, with its resampling transform recorded. Process sequentially; retain at most the current page and one continuation context, and delete intermediate rasters promptly. Prefer compact text/cell continuation records over retaining page images. Record actual model image tokens before generation when the engine supports it; otherwise refuse context overflow without truncation and report it. Tiny-font crops/higher resolution are separately named diagnostics, not free unreported retries.

Page/header context accompanies row groups, with chunk IDs and explicit expected/returned physical row coverage. Combine chunks by those identities, never by deduplicating equal values. A token-limit stop, missing chunk, unmatched row or overall timeout leaves table completeness unverified. The 600-second deadline covers recognition and all model/verification work; terminate the entire owned process tree/container, including native engines, and verify no orphan retains input or scratch files.

## Resource and privacy gates

First measure current-profile fit (four CPU cores, 4 GiB baseline / 6 GiB model). An OOM/time-out is recorded. A second named exploratory profile permits four cores, 16 GiB, one active job, 128 processes, no swap, 512 MiB tmpfs and a 600-second hard document wall timeout. These are experimental ceilings, not promised requirements. Report CPU thread settings, cold versus warm model time, peak container memory, image/prompt/output tokens and all failures. Do not combine results from different ceilings or precision under one score.

Prefer one-shot local engine processes communicating through bounded stdin/stdout/files; raw diagnostic logs are not exposed by the API. If a selected engine requires a server, it can run only inside the no-network experimental namespace with an unpublished loopback endpoint. Integrating that server into the interactive image requires a separately reviewed exact-address/port rule and fresh audit; the current firewall permits no arbitrary helper port. Do not relax policy just to make a demo work.

Verify every enabled weight, projector, tokenizer, chat template, dictionary/config and native engine against an independent manifest. Code and selected-weight license/notice review precedes downloads for the experiment. Reject unresolved provenance or required noncommercial terms; custom commercial terms remain conditional rather than silently accepted. No `latest` tags at runtime, implicit model fetching, URL images, cloud fallback, external schema resolution or unreviewed remote model code. Missing assets fail before a document is opened.

## Evaluation and decision gates

Use old 24 originals + ten variants for development/regression, separated by source/variant/packet cohort. Target 90 new originals, balanced across document families: 30 calibration and 60 blind holdout. Keep supplier/publisher/layout groups disjoint; target at least three calibration and five blind groups per family. Annotate full requested rows, missing facts, conflicts and source evidence before viewing predictions, with an independent second reader. Public samples do not establish customer production performance. If the source target cannot be obtained, record reduced scope without substituting seen cases into the blind set.

Provisional supervised-pilot gates, fixed before new runs: candidate field precision >=95%; field recall >=85%; complete ordered rows >=90%; exact full documents >=70%; per-family field recall >=80%. Apply these to delivered grounded data on the new standalone holdout; publish raw proposal metrics separately. Target p95 <=120 seconds for one page and <=300 seconds for two-to-five pages on the named CPU profile, and >=95% of all attempts in each size cohort completed within that cohort's target. A failed, unsupported or timed-out attempt is a deadline miss even if it returns an error quickly. Also publish successful-job latency separately, completion rate and observed hard-timeout count. Packets and derivatives remain separate stress results. Every attempted case stays in its denominator.

Freeze scorer semantics before generating predictions. Annotate each scalar/table as `present`, `absent` or `ambiguous`; only present facts have a single expected value. Field recall uses present requested facts; unresolved null on a present fact is missing, never correct. Any non-null selection for an absent fact is a false fill and reduces precision; report false-fill rate separately. Ambiguous facts require an explicit unresolved/conflict outcome, not an arbitrary winner. Correct abstention is reported separately and cannot inflate present-field recall. Exact-document success requires every present value and ordered row, correct abstention for absent/ambiguous requests, no extra values/rows and complete processing coverage.

Use exact typed value equality and the existing approved normalization rules. Compare complete row objects at their original indices; an inserted row shifts later indices and counts against them, rather than applying a best-match alignment. Denominator is all expected rows; report extra rows and exact whole tables separately. Preserve duplicate rows as separate physical records and check source-row evidence independently. Do not count an unknown/null array as an empty table. Scorer fixtures must distinguish these cases before any quality targets are evaluated.

Report exact tables, extra/missing rows, evidence correctness, unsupported values, recognition availability, full-document coverage, error categories and grouped uncertainty alongside those gates. A small convenience sample cannot certify a production error rate. Calibration thresholds are selected only on calibration data; a failed holdout is recorded, not retuned in place. Human correction time is a separate manual exercise on held-out outputs; do not assert labor savings without it.

Continue to a supervised pilot only if quality, resource, license and privacy gates all pass for the proposed scope. If only recurring layouts succeed, recommend a template-assisted product with its maintenance costs. If structure improves but semantic selection still fails even with corrected inputs, evaluate one stronger model or a justified training dataset before further parser tuning. If evidence/privacy/commercial rights fail, do not promote the candidate. No outcome of this spike authorizes automatic posting.
