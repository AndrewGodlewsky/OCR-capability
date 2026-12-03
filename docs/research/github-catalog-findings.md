# What the GitHub catalogue changes about the next spike

Research date: December 2, 2026. For the project owner deciding where to invest next.

**Yes: several repositories have implemented useful parts of this problem more thoroughly than our current spike. The best next step is to compare those specific techniques before building more extraction machinery ourselves.** No reviewed repository was demonstrated to meet our combined requirements: sensitive local-only processing, practical CPU execution, caller-defined schemas, exact ordered line items, trustworthy source evidence and calibrated confidence.

The strongest immediate references are **ContextGem for coherent reading units, ExtractThinker for page selection and packet invariants, gmft/Table Transformer for table structure, and Dolphin-1.5 for selective region reading**. LangExtract, DocETL and Unstract contribute grounding, bounded correction and reconciliation ideas. These are research recommendations; no dependency or runtime behavior changed.

## How the catalogue was used

The latest dated CSV in `A:\Claude\Github API` was `output_2026-11-29.csv`: 94,003,090 bytes, SHA-256 `f9affcc6ee938b95db51db6454b9ef4a755bab4abf25f5a2021db988c863c814`. It contains **280,393 records representing 280,358 unique repository IDs/names**; the smallest recorded star count is **200**, so its threshold is inclusive. Its completeness as a census of GitHub was not independently verified.

Screening searched repository names, descriptions and topics for business documents, OCR, layout/table recognition, document extraction, classification and schema mapping. This produced **2,119 broad candidate records**. A narrower description/name screen produced **131 records**, including false positives. A supplementary search for semantic operators and known related names surfaced DocETL, LOTUS and Palimpzest, whose descriptions did not match the original document-focused patterns. Thirty-one catalogue repositories were selected for source/documentation/model review across four lanes; review depth varies and is described in each note. This is not a security audit of all 2,119 matches.

The [selection ledger](github-catalog-selection.json) preserves the source hash, search patterns, counts, selected descriptions, snapshot stars/licenses and research lanes. Raw catalogue matches and fetched source snapshots remain in ignored `artifacts/research/github-catalog-20261129/`. The original CSV was read only and was not uploaded. Stars are a discovery signal, not an accuracy or maintenance score. Code/license claims below come from current pinned upstream sources, not the CSV's license column. Some inspected revisions postdate the catalogue.

## Best findings for our actual failure modes

| Repository | What it already does that is useful | Why it matters here | What is still missing |
|---|---|---|---|
| [ContextGem](https://github.com/shcherbak-ai/contextgem) | Converts Docling structures into coherent paragraphs and labeled table rows; preserves context and source identifiers; tests invalid references | Our bilingual page became 453 tiny elements, while another bill contained every target string but mapped none correctly | Business-role accuracy is unproved. References are optional and do not automatically cover every nested scalar; filtering page headers could lose invoice IDs |
| [ExtractThinker](https://github.com/enoch3712/ExtractThinker) | FTS5/BM25 page retrieval without an embedding model; explicit packet classification; checks page coverage/order and class IDs | Long packets consumed the model budget or produced conflicting document facts | Lexical selection can miss the answer. Its pagination merger can deduplicate genuine repeated items, so that component is unsuitable unchanged |
| [gmft](https://github.com/conjuncts/gmft) / [Table Transformer](https://github.com/microsoft/table-transformer) | Rows, columns, merged/spanning cells and headers before field mapping; table reconstruction diagnostics | Current fixed row IDs preserve detected rows but cannot repair incorrectly detected row boundaries | OCR/native tokens are still needed. Geometry does not decide whether VAT belongs in the requested item list |
| [Dolphin-1.5](https://github.com/bytedance/Dolphin/tree/80a3d85d58314a94fd6c741acf48b8fcb333240a) | Small 0.3B page/element model; layout-first, region-specific recognition; explicit float32 CPU branch | Offers a bounded alternative for missing scan content and complex regions instead of rerunning an entire packet through a larger model | Local speed/memory and business-schema accuracy remain unmeasured; generated parser text still needs evidence handling |
| [LangExtract](https://github.com/google/langextract) | Host-side alignment of generated quotations to source text, occurrence handling and alignment statuses | Correct proposals were discarded when our model invented source IDs | Fuzzy/partial matches default on; local Ollama lacks the library's custom `output_schema` option. It is not an arbitrary-schema/table replacement |
| [DocETL](https://github.com/ucbepic/docetl) | Context-preserving split/gather and bounded validation/refinement passes | Can carry document identity/table headers into chunks and check targeted omissions | Extra calls cost CPU time; model agreement is not truth. Default hosted models and executable configuration require a different trusted boundary |
| [Unstract](https://github.com/Zipstack/unstract) | Restricted constraint expressions, array aggregates, reconciliation/tolerance tests | Arithmetic relationships can expose wrong totals, missing numeric rows or inconsistent candidates | Passing arithmetic cannot prove complete/correct rows. Unknown checks must stay unknown; AGPL/platform scope is a separate adoption decision |

Exact implementation paths, test coverage and caveats are in the [schema/workflow review](catalog-schema-workflows.md), [structure/table review](catalog-structure-tables.md), [learned-method review](catalog-learned-methods.md), and [grounding/planning review](catalog-grounding-planning.md). Their pinned links are the evidence behind this table; repository homepages are provided for navigation.

## What I would change in the proposed third spike

The previous recommendation was directionally sound, but too generic. We now have concrete implementations and regression cases to study. My proposed sequence is:

1. **Compare a better document representation using the existing parser and model.** Borrow ContextGem's labeled reading-unit approach and ExtractThinker's packet invariants. Retain every original source occurrence and character span. Keep header/footer facts available even when filtering layout noise. Use host-issued source choices and exact alignment; preserve ambiguous occurrences. This is the cheapest way to determine whether input organization and reference handling account for much of the loss.
2. **Separate table topology from business row selection.** Compare gmft/TATR against current detected tables with identical native/OCR words and the same semantic mapper. Separately classify rows as headers, items, continuations, summaries or unknown. Record all merge/stack decisions and preserve duplicate physical items. RapidTable is an alternate scan-table candidate if OCR boxes are available; do not add every parser at once.
3. **Run a small region-reader comparison only where reading is the bottleneck.** Test pinned Dolphin-1.5 on selected development regions, then test automatic routing end to end. It is a more concrete small CPU challenger than immediately adding another large generic vision model. Qwen remains a distinct semantic/vision comparison if clean reading units still yield wrong field meaning. Hand-selected crops are diagnostic assistance, not production results.
4. **Add one bounded check/correction pass.** Apply original-schema and exact-source checks, row coverage checks, and caller-declared arithmetic relationships. Use pass/violation/unknown outcomes. A failed check can trigger one targeted reread or review; it must not silently replace values with calculated or guessed answers. Test the additional cost and false corrections independently.

The caller's schema stays dynamic within a documented supported subset. The intermediate representation organizes pages, regions, parties, tables and occurrences; it does not replace the request with a hardcoded invoice template. Meaningful field descriptions remain necessary when names such as `id` are ambiguous. Models trained on fixed entity vocabularies do not automatically understand a new caller schema.

Implement only the smallest adapters needed for these comparisons. Adopting several complete orchestration frameworks would introduce duplicate parsing, caches, provider routing and hidden merging policies. Where code is copied or a package adopted, retain its exact license/notices and review the dependency boundary; architectural ideas do not require importing the whole platform. No package is admitted by this research alone.

## Classifiers: the useful scope is narrower than a confidence oracle

There are existing models and pipelines for document type, page boundaries, layout classes, row structure and token/entity relationships. Those support narrow experiments such as selecting relevant pages or distinguishing item rows from summaries. PICK/Donut illustrate task supervision, but need images/transcripts/boxes/entity or JSON labels and do not provide unrestricted schema inference. Their training cost is part of the decision.

The source review also found confidence implementations that are model self-ratings or fixed mode-dependent constants. Neither is a measured probability that a returned field is correct. LOTUS-style cascades offer a later routing pattern, but agreement with a stronger model is not agreement with reality. Train/calibrate any correctness classifier on independently labeled outputs, split by supplier/layout group, and measure both retained coverage and missed errors. The catalogue supplies ideas, not the missing calibration data.

## Candidates I would not adopt as supplied

- **DocJev:** useful packet-boundary contract, but its supplied decision engines send text to hosted providers. Local OCR alone is insufficient.
- **DocStrange:** inspected public entry point defaults to cloud, while local mode requires a compatible GPU and has schema API inconsistencies. Its broad CPU wording is not enough.
- **Lift:** genuinely relevant schema-trained 9B visual extraction, but open weights are commercially restricted, CPU feasibility is unknown, and advertised hosted citations/verification are not open-weight features. A later licensed/hardware comparison may be worthwhile; it is not the CPU default.
- **Current Dolphin v2:** do not substitute it for the proposed pinned v1.5. The inspected v2 license differs materially despite MIT badges in some files. V1.5's code and model-card MIT declarations are promising admission evidence, not blanket rights clearance.
- **Indra, Chandra and optional LiteParse OCRia weights:** local/CPU paths exist, but their exact modified weight terms include commercial eligibility restrictions. LiteParse's native/Tesseract path is a separate candidate from OCRia. The reports preserve the different thresholds and versions rather than conflating them.
- **Parsr:** source contains useful structural ideas, but its README explicitly says it is unmaintained and security patches are not applied.
- **Large-table and document-ETL platforms:** their interfaces may be convenient, but they do not establish CPU extraction accuracy, source completeness or no-egress behavior. Keep Sparrow, LOTUS and Palimpzest as technique references until a specific need justifies their scope.

These are implementation/procurement gates, not an assertion that commercial software or copyleft software cannot be used in an enterprise. The exact usage and distribution model determines the required review. A permissive wrapper license does not license every bundled model.

## How to prove an improvement

First use a declared diagnostic subset covering fragmentation, wrong roles, invalid references, repeated/wrapped rows, extra summary rows, missing OCR and packets. Compare one intervention at a time with fixed model/schema/evidence rules, including the baseline's previous wins. A corrected-transcription or hand-cropped diagnostic may identify a bottleneck, but must be labeled as assisted input.

Then freeze the candidate and run all **24 originals plus ten variants** under a new experiment ID. Keep the historical reports and truth unchanged. Score correct/wrong/missing/extra values, relevant-page recall, physical occurrence conservation, ordered rows, complete tables/documents, evidence validity, latency, model calls and peak memory. All routing misses, timeouts, failed jobs and additional verification costs count. Report per-document wins/losses, so one large invoice cannot hide broad regressions.

Retain the four-CPU/6-GiB/600-second control profile; an expanded memory or GPU arm must be separate. Provision exact models explicitly, fail on missing assets, keep no-network containers before imports, and repeat real-engine privacy checks before using sensitive input. No candidate has passed those runtime gates in this research.

Finally evaluate an independently labeled, previously unseen supplier/layout holdout with predetermined error/coverage targets and review-time measurement. There is no defensible forecast of a particular accuracy increase from this source inspection. The result is a better-founded experiment plan, not a newly working extractor.

## Research verification

The catalogue checksum, record/unique counts, screening counts and all 31 selected metadata records were independently recomputed from the original CSV. All 142 distinct external URLs in these research notes were reachable when checked; local Markdown targets and reference labels resolved. Cross-review found no unsupported inference/CPU/license conclusion in the synthesis. Eight repository Python tests, both manifest checks and twelve Node checks passed. Candidate code and tests were inspected, not executed; no package/weight installation, document inference or new runtime/privacy benchmark occurred. The research changes documentation only. Final pushed-revision CI is checked separately.
