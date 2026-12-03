# Next accuracy experiment after the full-schema comparison

Research checked 2026-12-02. Proposed experiments only; no installation or implementation. Retain local-only CPU execution and dynamic caller schemas.

Recommend **structural repair first, followed by a small visual-region challenger**. Test Qwen3-VL-2B on selected page regions once the evidence/row interface is controlled. Keep reduced PP-StructureV3 as the alternative for missing or damaged parser output. Defer a larger model until a matched comparison identifies semantic capacity as the remaining constraint. These are proposed experiments, not demonstrated improvements.

## What the measurements justify

The completed comparison recovered 153/486 values, 10/58 ordered rows, and zero exact grounded tables/documents. Typed proposals contained 222/486 correct values before evidence filtering, but already underwent type/row/reconciliation rules: their difference from grounded results is not a recoverable accuracy guarantee. [Measured comparison](../spike2-comparison.md).

Failures have different causes:

- **Available text, unsuccessful mapping:** all seven LTA bill targets occur in normalized parser text, but neither scoring view recovered one. Pitney's 453 small elements consumed eight calls and 452.7 seconds without a correct value.
- **Evidence interface:** five of seven GVSU proposals match truth, but fabricated source references cause all values to be withheld.
- **Row relevance:** TCPDF recovered its two expected rows plus five summary rows. SimplyEdit recovered four expected rows plus a summary row and missed the requested total.
- **Missing recognition:** YJIT supplied only one seven-character element; Filedone misread rupee symbols. Structural cleanup alone cannot restore these readings.
- **Packet scope:** isolating the EPA invoice page recovered 2/4 values; the entire packet timed out. That is an oracle diagnostic, not an automatic selection result.

Model size is not an established cause. [Retained-record analysis](../benchmarks/layout-semantic-v2-analysis.md).

## What upstream sources establish

**Qwen3-VL-2B-Instruct:** the official GGUF repository supplies Q8/Q4 language weights and FP16/Q8 vision projectors and documents CPU support. This makes it a plausible small image-conditioned challenger; it establishes neither local accuracy nor acceptable CPU memory/latency. Start with Q8 plus FP16 projector to limit simultaneous changes; measure Q4 separately if resources require it. [Official model card](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF).

llama.cpp supports image input and local decoder/projector paths; projector GPU offload must be explicitly disabled for the CPU arm. Use local files, zero decoder GPU layers and `--no-mmproj-offload`, with pinned engine support verified before admission. [Multimodal documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md).

Its JSON Schema grammar supports only a subset, silently skips unsupported features, and is not automatically included in the prompt. Reject unsupported schemas/references before conversion, supply field meaning explicitly, permit unresolved candidates, and validate with the original schema afterward. Valid JSON cannot establish correct reading, role assignment or completeness. [Grammar limitations](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md).

**PP-StructureV3:** documented CPU execution, layout/OCR/table modules and structured JSON make it a parser challenger while keeping the mapper fixed. Disable unrelated formula/chart processing for the initial business-document experiment. Explicit model-directory controls matter: omitted directories can trigger downloads. Provision every enabled component locally and fail closed on missing assets. Its document parsing capabilities do not themselves select business fields or certify complete item lists. No local speed/accuracy advantage has been measured. [Official usage/configuration reference](https://www.paddleocr.ai/main/en/version3.x/pipeline_usage/PP-StructureV3.html).

## Narrow comparisons and gates

1. **Repair control:** keep saved Docling records and NuExtract 2B weights fixed. Separately test coherent reading units, bounded source-ID choices, and item-versus-summary selection. Classifiers may label row roles or select relevant pages; correctness classification requires separate held-out calibration. Preserve original spans, physical row identities and unresolved conflicts. Include baseline wins; report interventions independently before combining.
2. **Visual contribution:** compare Qwen3-VL-2B text-only, image-only and text-plus-image on identical development pages/regions. Include YJIT, Filedone, LTA and table-summary failures. Preserve crop transforms and verify quotations against source evidence. Image-only readings absent from canonical text remain separately reviewed proposals under the existing evidence contract. Hand-selected regions are diagnostic; score automatic selection end to end separately.
3. **Parser alternative:** compare Docling with reduced PP-StructureV3 using the same mapper, schema and evidence rules. Measure recognition, row boundaries and business-field results separately. Change model size only after these controls leave a demonstrated semantic gap.
4. **Freeze then hold out:** replay all 34 existing cases under new experiment IDs; preserve original truth and failure denominators. Report exact fields, extras/wrong values, evidence correctness, ordered rows, complete tables/documents, per-document wins/losses, timeouts, cold/warm latency and peak memory. Start with four CPUs, 6 GiB and 600 seconds; record any expanded profile separately. GPU remains optional and separately measured. Advance only with improved grounded results without worsening unsupported-value/critical-field errors under predefined budgets. Then test unseen supplier/layout groups with independently checked labels and measured review effort; set acceptable error/coverage thresholds before inspecting results.

Pin model/projector/tokenizer/template/config hashes, engine/build, dependency lock and container identity. Setup downloads stay explicit; runtime uses enforced no-egress Docker, UID 10001, no capabilities and credential-free workers. Repeat real-engine offline/native-call audits after deployment changes. Keep approval payloads and calibrated probabilities null until their separate gates pass. The [earlier model research](next-spike-local-models.md) remains the detailed asset/input-contract ledger.

## Additional catalogue research

The subsequent [31-repository source review](github-catalog-findings.md) makes this proposal more concrete: compare ContextGem-style reading units and ExtractThinker-style page selection/invariants first, then a gmft/TATR table arm or pinned Dolphin-1.5 region reader. Dolphin-1.5 is a newly identified small CPU parser challenger; current Dolphin v2 has different terms. Qwen remains a separate semantic/vision comparison if cleaner source structure still fails. This refines the proposed sequence; no candidate was installed or benchmarked by either research note.
