# Decisions

Each entry records the choice, why, and its consequence. New evidence can replace a decision; retain its history.

## D001 — Deliver a bounded working spike before the enterprise backlog (2026-12-02)

Use Python 3.12, FastAPI, a CLI, and one Docker image. Start with synchronous, isolated extraction requests and no persistent document store. This makes the complete path easy to run and test. Durable queues, tenants, review editing, and HA remain future work. The earlier enterprise plan is intentionally broader than this implementation.

## D002 — Establish an explainable CPU baseline, then measure GLiNER2

Use PDF text and geometry first; RapidOCR/ONNX handles raster content locally. Match explicit field labels and table headers using property names, titles, and optional `x-labels`. Evaluate an optional, locally downloaded GLiNER2 adapter for semantic candidates. Model-only matches are uncalibrated and require review. A label baseline gives us something measurable against which to judge the model; it is not a claim of general document understanding.

## D003 — Defer Docling and narrow the schema subset

The initial spike uses pdfplumber table geometry and OCR word positions, avoiding a second large layout model before the baseline is measured. Support closed nested objects, scalar leaves, and bounded arrays of flat objects. Reject references, schema combinators, regex, and nested arrays explicitly. Record these gaps rather than silently accepting unsupported schema semantics. Revisit Docling when held-out complex table layouts demonstrate the need.

## D004 — Keep uncertain results separate from accepted payloads

An accepted response contains `payload` and evidence. A review response contains `candidate`, issues, and evidence, with `payload: null`. All requested leaves must be resolved for automatic acceptance, including optional and nullable leaves; nullable does not authorize guessing absence. No defaults, constants, calculations, or unit conversion create facts. JSON Schema validation is necessary but does not certify factual accuracy.

## D005 — Work on main and preserve the other checkout

The repository's clean original checkout at `A:/Claude/OCR-capability` occupied `main`. Detached that clean checkout at its existing commit, then switched the active Orca workspace to `main`, preserving its planning files. All implementation commits and pushes will target `main`, as requested. No force push or history rewrite is needed.

## D006 — Synthetic data is development evidence only

Generate fictional PDFs and expected JSON together, including native, scanned, and mixed variants. Do not imply these results predict production accuracy. Supplier-layout holdouts and real authorized documents are the next evaluation gate.

## D007 — Require review for all OCR results after measured false acceptance

The first nine-document evaluation accepted two scanned shipping documents whose candidates differed from truth. Their OCR scores were not low enough to trigger the original threshold. Preserve that failed experiment in `docs/evaluation-initial-unsafe.json`. All OCR and mixed-page results now require review, even when the candidate validates against the schema. This intentionally reduces automatic coverage until real-document calibration supports a safer policy. The scan candidates remain available with evidence for testing; the service does not silently repair OCR using fixture knowledge.

## D008 — Use semantic model labels, but keep model output experimental

GLiNER2 2.2.0 with the pinned base-v1 checkpoint loaded and ran on CPU offline. A generic entity label (`value`) produced high-scoring wrong currency/amount spans from table rows. Preserve the initial suggestions in `docs/models/gliner-initial-suggestions.json`; supply the schema field path as a meaningful entity label in the adapter. Source-grounded text and high model scores still do not prove the field's meaning. Model suggestions remain a separate CLI experiment requiring review; they never override the baseline payload.

## D009 — Minimize format dependencies and use CPU-only PyTorch

Only date/date-time formats are supported, so depend on `jsonschema` plus `rfc3339-validator`, instead of the broad format extra that introduced an unnecessary GPL-licensed URI parser. Pin PyTorch resolution to its CPU wheel index. GPU acceleration remains a future, separately tested deployment rather than an untested CUDA dependency in the CPU image.

## D010 — Require explicit table coverage on every page

A regression test demonstrated that a native continuation page without repeated headers could otherwise be omitted while publishing the first page's rows. Require a complete matching table header on every page when an array is requested. Cover pages and unsupported continuations consequently need review. This conservative gate is preferable to asserting complete line items without layout/continuation analysis; revisit with Docling and held-out table tests.

## D011 — Separate offline proof from the interactive networking profile

Docker 29 in this environment left the host port unpublished on the internal-only bridge; HTTP connection tests failed while container health passed. Use a normal bridge with a loopback-only published port for the interactive single-container demo. Prove offline behavior separately with `docker run --network none`. Runtime code has no hosted inference calls, but the interactive Compose profile does not enforce an egress firewall. Production deployment must add network policy; do not claim application offline flags prevent every possible socket connection.

## D012 — Close native false-acceptance paths found in independent review

The reviewer reproduced wrong accepted results beyond the development templates. Added regression tests before fixes: preserve colon-containing item descriptions; send uncertain summary/footer boundaries to review; reject unrequested/unmapped physical table headers; reject the same evidence span assigned to different fields or arrays; flag side-by-side scalar labels; require decimal-to-JSON-number round trips without value loss. These checks deliberately prefer review to incomplete or misassigned native data. Proper physical-column/role modeling remains future work.

The review also found an old accepted download could remain available after loading new inputs. Classified that as a data-association risk, cleared results on input changes, and discard in-flight responses when inputs changed. Two dependency-free Node tests exercise actual page handlers without controlling a browser. Tiny-number underflow was likewise treated as a correctness issue despite its unusual input.

## D013 - Freeze public labels before measuring the extractor

The owner requested varied internet PDFs and research subagents. Three researchers gathered 24 originals from 22 publishers, with second-reader audits across all requested facts. Excluded one watermark-obscured field before scoring; preserved a conflicting invoice identifier as a documented source ambiguity. Frozen source/schema/truth hashes and exact extractor file hashes prevent silently changing the question after observing answers. The baseline implementation remains `a9b5ee1`; future improvements require a new experiment, and this observed corpus becomes development/regression data.

## D014 - Separate independent sources from stress variants and packets

Public samples are a convenience sample, mostly publisher demonstrations. Report 16 standalone documents, five annotated/duplicate-panel examples and three packets separately. Ten controlled derivatives come from four existing originals; never count them as ten independent suppliers. Original PDFs/raw recognition remain ignored because download access does not imply redistribution permission. The public EPA packet is a real record, but only four visible page-two facts are labeled; no redacted identity is inferred.

## D015 - Preserve benchmark runs and score semantic suggestions honestly

Reports refuse existing output paths; raw results use a unique run directory. Original downloads require exact checksums. Derived assets use a new directory per manifest version. `variants-v2-frozen.json` supersedes the unscored first variant catalogue solely to correct inherited `native_text` feature tags and preserve asset versions; truth is unchanged. PDFium page import can generate different document IDs on regeneration, so an equivalent new derivative must have a newly recorded hash, not pretend to be byte-identical. Raster recipes are deterministic under the tested dependencies.

GLiNER2 is compared on a ten-case subset declared before baseline outputs, using the same scalar schemas and recognized text. Measure the highest-scoring suggestion separately from whether the correct answer appears anywhere in a list. Arrays are excluded from both sides of this scalar comparison. A source span is not semantic proof, and no model suggestion becomes an approved payload.

## D016 - Prioritize layout and row reconstruction after external measurements

The public baseline matched 77/486 values, five of 58 ordered rows, and no complete candidate across 24 originals. One regular native invoice recovered its full four-row table; wrapped and stacked layouts failed even with readable native text. GLiNER2 top scalar suggestions improved recall (25/61 versus 7/61) but supplied 36 wrong answers. This evidence triggers the D003 revisit: compare a local layout/table parser and spatial role association next, retain strict publication/review controls, and test improvements on new supplier/layout holdouts. Do not invest in GPU acceleration as the presumed fix for structural errors. This extension intentionally leaves the production extractor frozen so these failure measurements stay reviewable.

## D017 - Expose caller-shaped best-effort data separately from approval

Add `/v1/extract-best-effort`, CLI and UI support for a JSON Schema or example template. Keep strict acceptance available. Metadata uses JSON Pointers beside data so the user's shape stays intact. Template values describe types, never answers; unknown scalars/arrays are null placeholders with explicit status/validation. Preserve the bounded schema subset instead of promising arbitrary JSON Schema support. The owner delegated implementation choices and requested this intent be incorporated.

## D018 - Expose raw scores, not invented confidence probabilities

Use the highest eligible local model score; fallback label/table candidates have unavailable semantic confidence. OCR scores stay separate. `calibrated` is false and `probability_correct` null. A score cutoff is caller policy, not server approval. Preserve alternatives, baseline conflicts and shared-span peer fields. Do not synthesize row/document confidence from child scores. Replay of 61 observed scalar fields found 19 wrong selections among 40 at 0.99; excluding known conflicts left 1 wrong among 15. This is not calibration, and calibration/supplier holdouts remain future work.

## D019 - Fix candidate loss and image/UI lifecycle failures found in review

The strict extractor discarded conflicting labels before the new mode could expose them. Add opt-in collection of all grounded label candidates while leaving strict abstention unchanged. Best-effort model calls retain the maximum score per span across overlapping windows; legacy suggestion mode keeps first-window behavior for historical comparison. Disclose the provider's 0.5 proposal floor. Tie scores use page/start/end order.

Image-to-PDF conversion inflated valid JPEGs beyond the upload cap and created child-owned temporary files that could survive a hard kill. Use direct, bounded image OCR and shared canonicalization instead. Guard asynchronous example/schema loading with input versions and block extraction while inputs are loading, preventing stale data downloads. Regression tests reproduce each material review finding. Hard timeout still returns an error, with no partial-result promise.

## D020 - Make the management story portable and evidence-based

Deliver six complementary architectural views and a 16-slide offline HTML briefing, with embedded licensed fonts, speaker notes and a source ledger. Use the existing navy/teal identity and clearly mark proposed enterprise components. Keep strict approval separate from best-effort field selection; preserve the public baseline and known-example replay as distinct measurements. Do not imply calibrated probabilities, operational readiness, measured labor savings or ROI.

Use editable SVG artwork and a small standard-library generator so future agents can update the diagrams and slides together. Render artwork with an offline SVG renderer and exercise navigation with Node; honor the owner's prohibition on browser automation. Browser appearance and printing still need a manual check. The presentation changes no extraction behavior and does not trigger a new frozen benchmark.

## D021 - Enforce confidentiality at the network boundary, not only through offline flags

The owner requested a deep local-only confidentiality audit. A synthetic TCP probe from the old interactive container successfully connected to an external IP, confirming that D011's offline-operation proof did not enforce no egress. The installed ONNX Runtime privacy policy also documents default-on telemetry. Disable telemetry before native initialization and through the ONNX API, and keep Hugging Face offline/token/telemetry controls enabled. These settings alone are not the security boundary.

Install a container-namespace nftables OUTPUT deny policy before any application import. Allow only API TCP replies and the exact local healthcheck destination, never a generic loopback exception that would permit Docker DNS. Retain Docker's default seccomp policy. Bootstrap receives four narrowly scoped capabilities, then drops UID/GID and all capability sets permanently. Fail closed on policy setup failure. Disable container swap and core dumps. Host/Docker administrators, browser extensions, backups and OS telemetry remain outside this boundary; direct Windows execution is development-only for this assurance.

## D022 - Reduce browser, credential, model and diagnostic exposure

Reject nonlocal Host and cross-origin browser requests before parsing. Authenticate configured tokens before multipart spooling. Add no-store, exact script/style CSP hashes, no-referrer and framing restrictions, including generic unexpected-error responses. Restrict worker environments and suppress parser/model stdout/stderr for every CLI/API mode. Restrict image parser selection before opening a file. Pin trusted model hashes in the application rather than trusting a manifest next to replaceable weights; setup cannot rewrite that trust policy. Reject late initialization of cached HF offline settings.

These changes address observed gaps; they do not establish a production certification, exhaustive native-binary audit or an absolute no-leak guarantee for the whole PC. Record image/source hashes, package versions, packet and native-system-call observations, deliberate blocked probes and unverified boundaries in the privacy report. Preserve earlier accuracy benchmarks; security hardening is a separately measured runtime change.

## D023 - Test document structure and semantic selection as separate failure sources

Research across current local parsers, extraction models and deterministic alternatives supports a bounded second experiment: start with Docling plus NuExtract-2.0-2B, challenge the parser with reduced PP-StructureV3 using the same mapper, and compare direct-image Qwen3-VL-2B. This priority reflects fit, provenance and testability, not a measured winner. Official CPU artifacts do not establish acceptable speed or memory here. Larger models and other reserves require a named failure hypothesis before expanding the comparison.

Keep the existing service and frozen evidence unchanged while candidate environments are isolated. Count image verification costs, unsupported values, missing rows, timeouts and failures. Begin with current resource limits and a separately labeled higher-memory CPU profile. Public/fictional calibration and unseen source groups precede any generalization claim; private evaluations require a separate local-only corpus. Preserve null approval payloads and unknown confidence where calibration is absent.

Review exact code and weight licenses independently: attractive repository licenses can hide restricted weights, and local-capable SDKs can default to hosted services. Provision explicit trusted assets and repeat actual containment verification before integrating any winner. The [recommendation and source ledgers](docs/next-spike.md) and [task plan](docs/superpowers/plans/2026-12-02-layout-semantic-spike.md) record proposed scope, budgets and proceed/narrow/stop criteria. This decision authorizes the design direction; this research delivery contains no new model installation or inference result.

## D024 - Test learned error detection separately from extraction and calibration

The owner asked whether classifiers can assess correctness. Research supports a small local classifier using multiple document/extraction signals as a review-routing experiment after the extractor is frozen. Compare it with rules and existing scores; separate training, calibration and supplier/layout holdouts. Text plausibility, OCR transcription fidelity, correct business-role assignment and table completeness are different targets. A classifier can filter or rerank candidates but cannot recover absent candidates without a separate extraction step. Record CPU/feature-generation cost, retained coverage and missed errors, not classifier accuracy alone. The [evidence note](docs/research/correctness-classifier-evidence.md) records positive findings, domain-shift limitations and an unresolved arithmetic inconsistency in one recent paper's headline result. This is proposed research, not a trained verifier or calibrated confidence claim.

## D025 - Isolate spike projects while sharing evidence and objectives

The owner requested a monorepo for multiple independently built/tested approaches. Move the existing project/lock, source, tests, Dockerfile and deployment bootstrap to `spikes/baseline`; reserve `spikes/layout-semantic` as explicitly planned. Use independent environments and locks rather than one dependency resolver, because OCR/model stacks can conflict. The standard-library manifest runner and dynamic CI matrix provide the same command vocabulary for every implemented spike. Reject execution of planned entries; registering a placeholder is not a successful experiment.

Keep root Compose launchers, fictional samples, frozen public labels/reports, baseline evaluation/setup adapters and local private state in place. Preserve container `/app` layout and locked dependencies. Adjust only native sample lookup and host build/audit/hash paths. Historical source hashes retain their logical `src/docjson/...` keys; missing source trees fail closed. Native `.venv` at root is left as inactive local state, not silently moved or deleted. No new extraction algorithm is part of this refactor.

Independent review found whole-repository baseline lint would impose baseline rules on future sibling spikes. Scope baseline lint/format to its own project and explicitly owned root adapters. New spikes must provide their own meaningful tests, offline evaluation and containment audit, with separate image/output identities. Shared labels do not make the existing baseline runner provider-neutral. [Operating conventions](docs/monorepo.md) describe the boundary and registration process.

The next-spike plan now targets a separate experimental service/image rather than adding its implementation to baseline. Contract reuse must be explicit and versioned or vendored with tests; source ownership and independent environments remain intact. Root Compose continues to select baseline.

## D026 - Deliver the first runnable increment before promoting a full experiment

The owner requested starting the planned successor. Build the isolated asset/runtime foundation and one-page scalar path first. Use Docling 2.156.0, explicit English Tesseract CLI OCR, Heron layout and accurate TableFormer V1; use official NuExtract 2B Q8 plus its BF16 projector with pinned CPU llama.cpp. One lock isolates this spike from baseline; separate parser/semantic images avoid loading both stacks together. The first mapper supports up to 25 top-level strings after bounded schema admission. Unsupported shapes fail explicitly, while arrays/packets/complete rows remain pending. Keep the registry planned and add a clearly named foundation CI job; passing smoke tests is not passing the eight-task experiment. Cost: this increment cannot answer the full real-world feasibility question yet.

## D027 - Record model provenance defects and prompt failures explicitly

Independent publisher LFS hashes anchor the selected assets. The NuExtract GGUF card names an inconsistent base model; both artifact headers and original checkpoint configuration identify the intended Qwen2-VL-2B and consistent MIT/Apache declarations. Admit only these exact files for experimentation, retain the discrepancy and unpublished conversion/training-chain limits. Preserve notices and engine/model/image inventories. See the [admission evidence](docs/research/spike2-asset-admission.md).

The first prompt incorrectly included description JSON in source context; NuExtract returned description-shaped objects, and projection withheld every field. Preserve that failed v0 result. The separately identified v1 moves plain-language field instructions before the document-context section and recovers the requested fictional scalars. This is development on seen inputs, not holdout evidence. No raw score becomes a probability, and unique text matches do not certify business roles.

## D028 - Contain native engines and resolve only the container's own hostname locally

Batch execution uses no-network namespaces, read-only mounts/root, UID 10001, zero capabilities, bounded resources and owned-container teardown. The helper endpoint is unpublished, fixed to 127.0.0.1:18081. Native tracing caught two blocked DNS calls from Tesseract version reporting through libcurl/LDAP's own-hostname lookup. Set a fixed container hostname and its loopback hosts entry; the repeated observed workload then made zero forbidden calls. This removes a local-resolution side effect, not an egress boundary. Keep the namespace enforcement and repeat audits after changes. The host runner rejects network Docker endpoints so a remote context cannot silently become the processing machine.

Review identified format-validation, malformed-JSON and completed-process limit gaps. Regression tests now cover date/date-time, duplicate keys/nonfinite JSON, oversized output on quick exit, expiration during container creation and real child cleanup. Also leave shared source spans ambiguous between requested fields. All responses remain unapproved. These safeguards do not certify the entire host/browser or every future library path.
## D029 - Compare full candidates without claiming the research roadmap is complete

The owner explicitly requested completion of the next spike and comparison with the first. The deliverable is the recommended Docling/NuExtract CPU batch path on the same 24 public originals and ten variants, with typed/nested fields and ordered item rows. Paddle/Qwen challengers, new calibration/holdout data and an interactive service remain separate work. The earlier scalar smoke is historical evidence, not completion of this goal. The registry remains `planned` until meaningful uniform model-backed CI/evaluation/audit commands are registered; the batch implementation and measured report are available independently.

## D030 - Let physical rows constrain generation, then validate every proposed value

Docling supplies stable table/cell/row identities. The first full invoice prompt used a generated array; NuExtract repeated the same three rows until its output limit. Preserve that failed attempt. The revised prompt supplies fixed physical row keys and projects them back into source order. Equal rows remain distinct. Exact caller-label/header matches narrow evidence; numeric matching cannot start inside a hyphenated identifier. Missing/ambiguous quotes, invalid original-schema values and overlapping evidence assigned to competing fields remain unresolved. Ancestor object descriptions travel with nested leaf fields, so arbitrary names retain their business meaning.

This improves the bounded extraction interface, but cannot recover a table the layout model missed or prove that a row belongs to the requested business table. Raw proposals and lower-level source cells are retained. Exported text/table items still lack reliable links to native/OCR cells; cross-page row continuation, packet selection and completeness remain unknown. Approval payloads and calibrated confidence stay null.

## D031 - Freeze the comparison and distinguish its scoring views

The new experiment preserves every frozen PDF/schema/truth and historical report. A reduced historical-candidate archive enables re-scoring from a fresh checkout without publishing complete page text. Original result hashes and legacy metrics are checked before the common scorer runs. Both approaches use `nonnull-ordered-v1`: null means abstention, extras cost precision, and rows must match the expected order exactly. The separate `typed_proposals` view measures normalized values with valid physical row identities before evidence filtering; it is not raw-model precision. Unknown/duplicate/malformed row counts and raw responses remain separate observations.

Four CPU cores, 6 GiB, 16 generation calls, 6,144 input tokens, 2,048 output tokens and a shared 600-second document deadline are fixed for this run. Whole packets receive no annotated-page oracle. Timeouts/failures count against the same requested-value denominator; no response-prefix repair or automatic retry improves their score. Immutable image IDs alone are insufficient provenance: the benchmark also verifies source inventories inside both images against recorded files. Historical native-Windows latency is reported separately from fresh Linux-container cost, with no controlled speed-comparison claim. All 34 cases are seen development data, not a holdout.


## D032 — Restart the full comparison after correcting source attribution

The first full-schema experiment was stopped after eight completed cases because merged Docling text was copied into every provenance region, sometimes across pages. This could make an apparently grounded answer cite the wrong source. Docling's installed serializer uses `orig[start:end]`; v2 now validates and retains those original spans, withholding invalid/missing associations. Same-page and cross-page regressions failed before the fix and pass after it. A fresh reviewer confirmed the contract.

Keep the incomplete v1 receipts as failed engineering evidence and restart all 34 unchanged frozen cases as `docling-nuextract-full-v2`. Rebuild and verify image inventories, rerun fictional full-schema extraction and native-call audits before measuring. This is a correctness repair, not a new scoring policy or tuning to improve observed accuracy. The cost is repeating work; trusting incorrect evidence would invalidate the comparison.

## D033 - Preserve failed benchmark attempts and repair the JSON transport separately

The complete v2 comparison exposed two parser-to-model failures: an upstream TableFormer logger wrote a warning before the parser JSON. Reserve a dedicated non-inheritable result descriptor before provider imports and redirect ordinary stdout to stderr through shutdown. This also contains cached Python loggers, native writes and child-process diagnostics without guessing which lines to strip. Regression tests failed before the correction and pass after it.

Keep all 34 frozen results, including the two failures. Retest only those affected cases under a separate transport experiment, alongside a fresh exact fictional extraction and native-call audits. The extraction algorithm, prompt, scorer, labels and input bytes do not change. Do not merge the retest into the old aggregate or call the latest code a new full 34-case run. The upstream warning also reports dropped cells; repairing its output channel does not restore those cells.

The completed comparison improves requested-value recovery but produces no exact grounded documents or tables. Proceed only with targeted source-linking, reading-unit, table-selection and packet experiments, then an unseen supplier holdout. Keep classifiers as a separate measured hypothesis; no confidence-calibration or production-readiness claim follows from this spike.

Both affected-case retests completed after D033: FedEx recovered 1/8 grounded values and the rotated bill 0/24. The exact fictional check and both fresh native-call audits passed. Keep this as integration verification and failure evidence, not an improved full-corpus score.

## D034 - Compare existing document components before expanding custom extraction

The owner supplied a local GitHub catalogue and requested a deeper search for better approaches. Screening the November 29 CSV and inspecting 31 selected repositories found concrete reusable designs for coherent reading units, page coverage, table topology, exact-source alignment and bounded reconciliation. Prioritize controlled comparisons of those techniques with the existing parser/model held fixed, then one admitted small region/table challenger. The [catalogue report](docs/research/github-catalog-findings.md) and pinned source ledgers record the evidence and limitations.

Do not select dependencies from stars, self-hosted labels or wrapper licenses alone. Some supplied paths send document text to hosted engines, deduplicate physical rows, use uncalibrated confidence constants, or silently relax constraints. Code and weight terms differ across versions, including Dolphin-1.5 versus v2 and LiteParse's native/Tesseract versus optional OCRia path. Admission requires exact artifacts, compatible terms, original-schema/evidence invariants and a fresh contained runtime measurement. This decision prioritizes research; it does not admit packages, alter runtime behavior, replace frozen results or claim an accuracy gain.

## D035 - Evaluate GPU extraction and document reading as separate hypotheses

The owner asked how GPU availability changes the recommendations and requested a closer assessment of NuExtract3 and PaddleOCR-VL-1.6. The [candidate review](docs/research/nuextract3-gpu-candidate.md) prioritizes NuExtract3 for direct schema-guided extraction and PaddleOCR-VL-1.6 for a controlled reader comparison. External value-F1 evidence supports testing NuExtract3, but weak long-document results, missing citations and benchmark recovery behavior prevent a complete-document claim.

This is research admission, not a hardware purchase, dependency adoption, implementation or permanent replacement of the CPU baseline. Preserve caller-schema validation, repeated physical rows, source evidence and explicit incomplete outcomes. Avoid SDK array deduplication and silent page dropping; neither model supplies calibrated field confidence. Any GPU implementation needs pinned assets, measured resource limits and a fresh actual-runtime privacy audit. The recorded recommendation is not a new local accuracy result.

## D036 - Build an independent extraction and confidence experiment

The owner approved the next spike. `spikes/field-confidence` evaluates NuExtract3 Q8 GGUF with the official BF16 image projector on the available RTX 5080, retaining a separate CPU engine. Pin model bytes and llama.cpp source; do not use a wrapper that repairs truncated JSON or deduplicates physical rows. The existing two spikes, frozen labels and historical reports remain unchanged. Compare typed proposals and source-matched values separately with the existing ordered scorer. GPU latency is a different hardware experiment, not a matched CPU speedup claim.

Use native PDF words and local Tesseract as independent source signals before adding another learned OCR reader. Ambiguous source locations remain withheld. Re-reading at most four uncertain fields is a separate arm: preserve original and revised proposals, count improvements and regressions, and withhold disagreements from grounded data. This deliberately measures correction separately from confidence-based filtering. Whole-page field-specific re-reading does not yet implement crop zooming or prove table completeness.

Preassign 12 fictional layout groups across training, calibration and test before inference; four related documents per group never cross splits. Fit a small logistic classifier and a separate sigmoid calibrator only when both classes have sufficient observations. The public corpus remains a seen development transfer test. Experimental probabilities are not production probabilities; an insufficient fit, changed configuration or unsupported domain returns unavailable confidence. Automatic approval remains disabled. Real supplier labels and a fresh domain holdout are still required.

Enforce Docker network denial before imports, unprivileged read-only workers, fixed unpublished loopback inference, verified local assets and explicit resource/deadline limits. The GPU driver/runtime expands the trusted computing base and requires a fresh native-call audit. Build-time downloads are separate from document processing. NVIDIA container terms are separate from the model's Apache-2.0 license and the engine's MIT license.

## D037 - Retain the stronger extractor; reject unsupported confidence and reread gains

The final v2 comparison freezes the corrected implementation at `4f5d08b` and uses one immutable GPU image for 34 A jobs, 48 fictional jobs and 34 C jobs. An independent review first exposed missing full-denominator confidence filtering, incomplete runtime binding and an unrelated 200-row projection limit. Regression tests reproduced each issue before correction; pre-review observations remain separate. No historical labels were changed.

NuExtract3 proposals recover 471/486 original requested values with 18/24 exact proposed documents. Source checks retain 272 correct values of 280 returned but withhold 199 correct proposals. Preserve both views: strong extraction does not establish correct physical-cell association or completeness. Keep human review and `payload: null`; improve evidence association as a separately measured intervention.

The 48 fictional documents produced no wrong training or calibration proposals. Return unavailable confidence rather than manufacturing negative labels, calling source-withheld values wrong, fitting to the seen public test set, or presenting raw signals as probabilities. The classifier and sigmoid paths are tested, including artificial balanced fixtures for native-call auditing; useful calibration remains unproven. Collect representative supplier errors with preassigned training/calibration/holdout groups before claiming consumer threshold reliability.

Ninety-three bounded scalar rereads changed five values, all regressions and no fixes. Keep rereading off by default. Array-index-only rereading had already failed a fictional smoke and was excluded before the final freeze. A future crop/physical-row verifier needs its own arm; model agreement is not independent truth.

Preserve the original Windows-generated fictional PDF bytes in a small, fictional-only archive. Linux regenerated raster bytes differed; the materializer validates each PDF/schema/truth hash and restores the original JSON newlines. Git attributes preserve the original manifest and measured receipts byte-for-byte. This changes storage of new experiment artifacts, not label values or historical benchmark files.

## D038 - Preserve the owner-supplied shipment as a private regression fixture

The owner requested reuse of the three-document shipment test and supplied reference answers. Freeze original PDF/schema bytes, owner reference, the exact first-run schema adapters and saved outputs under ignored `artifacts/local-evals/shipment-v1`, with a local backup archive. Commit only a content-free descriptor containing hashes, shared offline scoring code and instructions. This makes the test discoverable to future agents without publishing sensitive documents or values. No inference is rerun and no historical public benchmark is changed.

The standard-library scorer accepts combined predictions from any spike, preserves missing-case denominators, strict row order, null semantics and numeric type distinctions, and records caller-provided run provenance. Require a fresh result directory and an explicit original/adapted-schema profile. Reference answers and baseline predictions must never be mounted into model workers. The three PDFs form one already-observed shipment group; use them for regression, not a new holdout or production calibration claim. CI exercises invented fixtures only; actual private-data verification is a separate local check.

## D039 - Preserve the second shipment independently and select cases explicitly

The owner requested the four-document second shipment as another future-spike evaluation. Freeze it as `shipment-02-v1` without changing `shipment-v1`: original PDF/schema bytes, answers supplied after inference, all six extraction passes, schema partitions, joint source checks and original grades. Retain local backup and manifest hashes, publishing only the descriptor and generic tooling. The shared command now selects the case explicitly; restored fixtures must match that case's pinned manifest.

Use `field-confidence-partitioned` to distinguish the invoice/customs two-pass baseline from the first shipment's schema profile. Keep all requested fields and failed-case denominators. Scores remain `local-exact-v1`; case selection does not change equality or grading. Both shipments are already-observed regression groups, not seven independent supplier holdouts. CI uses invented data; sensitive fixtures remain local.

## D040 - Propose a separate Azure experiment without changing the local runtime

The owner requested deep Azure research, a presentable HTML plan and a management proposal. Prefer a bounded GA Content Understanding experiment with our own schema adapter, evidence/validation contract, asynchronous job state and review policy. Use Queue Storage as the modest private pilot option; Service Bus private connectivity requires Premium. Treat GPT-5.2 US Data Zone as a priced candidate subject to analyzer/tenant compatibility, not a confirmed deployment. Keep preview agentic features, alternate models and labeled examples as separate experiment arms.

The proposal separates verified rates from unmeasured token/retry/review assumptions and platform allowances. It discloses cloud processing, transient and model-monitoring retention, CMK gaps and service-to-model network exceptions. Cloud upload authorization is not inferred from a research request. Preserve both private fixtures locally until permitted cloud use is explicit, and keep automatic acceptance disabled during a pilot. Offline shadow acceptance and fresh supplier holdouts are required to assess thresholds without a vacuous zero-error claim.

Deliver a self-contained reading proposal with a local calculator, 20-slide deck, three architecture views and source-backed research. Reuse the project visual system and embedded fonts, preserve historical slides, and verify artifact regeneration in CI. Browser and print review remain manual under the owner's no-automation preference.


The owner subsequently estimated approximately 10,000 pages per month. Use that as the primary Azure planning workload and retain the larger volumes as growth scenarios. This does not confirm region, peak concurrency, token usage or review rate; the existing calculator default and cost arithmetic are unchanged.
