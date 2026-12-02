# Recommended next spike: document structure plus semantic extraction

**Keep the local service and security work. Replace the assumption that words and simple label rules are enough.** The next spike should compare a layout-aware pipeline with a direct-image extraction model, then measure both against complete business JSON. My first implementation choice is **Docling standard PDF conversion plus a small NuExtract model**, with **reduced PP-StructureV3** challenging the parser and **Qwen3-VL-2B** challenging the complete image-to-fields route.

This is a research-backed proposal dated December 2, 2026, not a claim that any new candidate already works here. No candidate packages/weights were installed and no new accuracy or speed benchmark was run. The owner requested research and a plan; the existing application is unchanged.

## What we learned and what the next spike must prove

The [measured baseline](public-benchmark.md) recovered 77/486 requested values, five of 58 complete ordered rows and zero of 24 complete documents. The separate GLiNER2 comparison selected 25/61 scalar values correctly. Later caller-shaped output and security improvements did not establish a new end-to-end public accuracy result.

Three different problems need different measurements:

1. **Reading:** did the required characters survive native extraction or OCR?
2. **Structure:** do we know which section, party, table cell and business row each value belongs to?
3. **Meaning:** can we select the right facts for the caller's requested fields?

A page can contain two correct addresses while the output assigns the buyer's address to the seller. A table can contain every correct word while splitting one wrapped item into three rows. Replacing OCR alone cannot establish that either problem is fixed.

## Repository findings and selection

The linked research notes contain exact source/model revisions, license evidence, runtime paths and unresolved questions. A repository's code license is not automatically the license for its weights, OCR dictionaries, fonts or dependencies.

| Candidate or method | What it contributes | Recommendation for this spike |
|---|---|---|
| [Docling](https://github.com/docling-project/docling) standard pipeline | Native/OCR content, layout, reading order and table structures with provenance | First parser. Preserve document objects/cells instead of flattening everything to Markdown. Separately evaluate its beta extraction wrapper only if it reduces integration work without losing our evidence/termination contract. |
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) PP-StructureV3 | Layout, OCR and structured table results | One reduced CPU challenger. Use a compatible PaddleX version and named submodels; do not assume its large default configuration fits our current container. |
| [NuExtract](https://github.com/numindai/nuextract), selected 2.0-2B GGUF | Extraction-specialized mapping from text into typed templates | Small CPU semantic control. Begin with official Q8 weights and a verified prompt recipe. Current NuExtract3 is a larger successor to test conditionally, not an assumed CPU upgrade. |
| [Qwen3-VL](https://github.com/QwenLM/Qwen3-VL), selected 2B Instruct GGUF | Direct image-conditioned field selection and a text-only comparison | First direct-image challenger: explicit official CPU decoder/projector recipe. Its business accuracy and evidence quality remain unknown. |
| [GLM-OCR](https://github.com/zai-org/GLM-OCR) 0.9B | Document recognition and JSON-template extraction | Small smoke-test reserve. Local inference exists, but the checked SDK configuration enables hosted MaaS. Audit direct local artifacts; never inherit those defaults. |
| Granite Docling / SmolDocling | Learned conversion to document structures | Recognition alternatives if the chosen parsers lose content. Conversion scores are not business-field accuracy; current successors have different runtime requirements. |
| [invoice2data](https://github.com/invoice-x/invoice2data), native forms, pdfplumber/Camelot | Cheap extraction for known layouts, actual form fields, or regular tables | Narrow controls. Record template setup/maintenance costs and test on later documents from the same supplier. They do not satisfy unrestricted unseen-layout extraction by themselves. |
| Marker / Surya / MinerU | Current CPU routes exist | Conditional reserves. Exact model-license restrictions or missing artifact provenance prevent treating them as an unconditional enterprise default. Old claims that all are GPU-only or share the same license are inaccurate. |
| olmOCR / DeepSeek-OCR 2 / Unstructured | Other transcription/layout approaches | Reserve comparators, generally extra hardware/integration/privacy work. Do not integrate every candidate before measuring the first two approaches. |

Evidence: [CPU parsers and exact asset licenses](research/next-spike-cpu-parsers.md), [local models and official CPU artifacts](research/next-spike-local-models.md), [alternative methods and commercial restrictions](research/next-spike-alternatives.md), [runtime/default hazards and evaluation limits](research/next-spike-runtime-and-evaluation.md).

The priority is an engineering judgment about fit and testability. It is not a claim that Docling or NuExtract won a comparison. If the direct-image route is materially better within the same limits, it should win.

## Proposed experiment, in order

| Stage | Work | Decision it enables |
|---|---|---|
| 1. Asset and CPU feasibility | Resolve licenses, exact files, dependency locks, prompt templates and no-download startup. Smoke-test fictional native/scanned pages. | Reject candidates that cannot be used, contained, loaded or completed within the declared resource budget. |
| 2. Diagnose reading versus meaning | Run the same semantic model on old recognized text, then independently corrected development transcription/layout. | Determine whether missing content or field selection is the limiting factor. Corrected input is an oracle diagnostic, never an end-to-end success claim. |
| 3. Compare structures and full outputs | Docling + NuExtract; reduced Paddle + the same NuExtract; Qwen image extraction with the fixed baseline recognizer used only to verify evidence. Preserve one native/template control. | Identify whether gains come from structure, semantic selection or image access. Include the verifier's cost; score raw and delivered values separately. |
| 4. Build one reviewable path | Take the winning configuration, add bounded packet selection, row continuity, evidence checks and caller-shaped projection. | Produce an end-to-end candidate whose errors are visible and whose input/output contract remains stable. |
| 5. Freeze and test unseen sources | Choose settings using development/calibration only; evaluate once on source/layout groups not used for tuning. | Decide whether to continue to a supervised pilot, narrow the supported layouts, or stop the general approach. |

Do not benchmark every parser against every model. Start with the three full-output arms above; add GLM-OCR or NuExtract3 only if a named failure and a successful loader/privacy smoke justify the added comparison. Do not fine-tune models before those diagnostics establish what training would need to fix.

## What the resulting capability would do differently

The proposed path is: identify logical documents/pages, preserve native text and image regions, recover sections/tables, request schema-driven proposals, verify source links and structure, then return caller-shaped data plus field metadata. The implementation design specifies the record formats and failure behavior.

Field names remain dynamic within the existing supported schema subset. Titles/descriptions communicate meaning; a type-only property named `id` cannot reliably distinguish invoice, purchase-order and shipment identifiers. The model receives field meaning as well as output constraints. Defaults and examples describe the request; they are never evidence for a value.

Each table row retains a physical identity independent of SKU/value equality. Wrapped text, repeated headers and cross-page continuations require explicit handling. Packets must not merge separate invoices simply because their tables look similar. Ambiguous document selection returns a review outcome; an optional page-range/document-type selector gives the caller a precise way to disambiguate.

Generated answers and generated confidence numbers are not trusted facts. Validate original schema rules separately from grammar-constrained decoding. Keep raw proposals, conflicting alternatives and processing coverage. Image-only values that cannot be linked to verified text remain visibly unverified proposals; do not invent text offsets. Experimental responses keep `payload: null` and do not alter current strict acceptance.

The owner's classifier follow-up adds a bounded correctness-estimation experiment after a candidate extractor is frozen: compare rules/raw-score thresholds with a small classifier combining OCR, source association, ambiguity and optional independent-reader signals. Train on development outputs, calibrate separately and test on unseen source groups. Measure errors caught at a fixed review budget and coverage at fixed precision. This can improve selection/review routing, but cannot recover facts that no candidate contains. See [research evidence and limitations](research/correctness-classifier-evidence.md) and [local verifier options](research/correctness-classifiers.md).

## Hardware, privacy and success gates

CPU remains mandatory for the first comparison. First measure fit in the current four-core 4/6-GB profiles; record failures. Then permit a separately labeled **four-core, 16-GiB, single-job experimental profile**, with no swap and a 600-second hard document timeout. This is a proposed research ceiling, not a measured minimum requirement or a change to the current deployment. Initial measured scope is one-to-five-page documents and tables up to 100 rows, subject to explicit context/output budgets. Larger admitted inputs are stress cases with visible incomplete/budget outcomes. GPU results, if available, are a separate cost/quality experiment. No GPU purchase is assumed.

New models and parsers must pass a fresh synthetic-only privacy audit. Provision public assets explicitly, use local paths, fail on missing assets, disable hosted clients/telemetry, and retain kernel containment. Never expose a helper inference port or quietly add a broad loopback exception. Native executables, model servers and image processors are included in the audit. Whole-host/browser limitations remain as recorded in the existing privacy report.

The provisional decision targets for a **supervised pilot**, selected before new inference, are at least 95% candidate field precision, 85% field recall, 90% complete ordered-row accuracy and 70% complete-document accuracy on the new standalone holdout, with at least 80% field recall in each document family. These are proposed engineering targets, not customer-agreed production tolerances. Report all metrics even if targets are missed, and do not count declining every document as success.

Measure latency, peak memory, unsupported proposals, missing/extra rows, coverage and human correction effort alongside accuracy. Proposed usability targets are CPU p95 at most 120 seconds for single-page documents and 300 seconds for two-to-five-page documents, under the named profile; at least 95% of all attempted cases in each size cohort must finish within its target. Timeouts and failed jobs count as deadline misses, not exclusions from a flattering latency average. Long packets are a separate stress cohort. Neither these limits nor a small successful holdout certifies production error rates. Financial posting remains outside this spike.

Use the existing 24 originals and ten variants as development/regression data. Target 90 newly labeled public originals: 30 calibration and 60 blind holdout, balanced across the three families and disjoint by publisher/supplier layout group. This public/fictional run can begin without private documents. An authorized real-business corpus would be a separately enabled local evaluation, with sensitive metadata/labels/results also excluded from Git. Public samples alone limit the conclusion to public-sample feasibility. This sample target is a planning choice, not a power calculation. If enough distinct groups cannot be obtained, report that limitation rather than recycling seen layouts as a holdout.

## Deliverables and investment decision

The next spike should deliver one working experimental PDF/schema route, reproducible pinned images/models, a failure-preserving benchmark, source-linked review candidates, measured CPU cost, a repeated privacy audit and a management report that states which document families are viable. Success may justify assisted extraction for a bounded set of documents; reliable unattended processing is a later, separately evidenced decision.

Implementation details: [design](superpowers/specs/2026-12-02-layout-semantic-spike-design.md), [task-by-task plan](superpowers/plans/2026-12-02-layout-semantic-spike.md) and [tracking issue 7](https://github.com/AndrewGodlewsky/OCR-capability/issues/7). This research does not install or activate the proposed stack.
