# Runtime and evaluation traps in the next spike

Checked December 2, 2026. Research only: source/configuration/model metadata were read; no candidate was installed or executed. These findings complement the [CPU parser](next-spike-cpu-parsers.md), [local model](next-spike-local-models.md), and [alternative-method](next-spike-alternatives.md) investigations.

## GLM-OCR is a worthwhile conditional direct-image candidate

The inspected repository is [zai-org/GLM-OCR at 0288f96bb9e78cb439883eaa725eeae90bd177c5](https://github.com/zai-org/GLM-OCR/tree/0288f96bb9e78cb439883eaa725eeae90bd177c5). Its code is Apache-2.0; the [selected model card at 2e85a62840ccac27daa451df36c736c4636b8628](https://huggingface.co/zai-org/GLM-OCR/blob/2e85a62840ccac27daa451df36c736c4636b8628/README.md) declares MIT weights. The card describes a 0.9B model and both transcription and information extraction prompts. Its extraction example is a nested JSON template, not a demonstrated implementation of every JSON Schema assertion. No evidence here establishes accurate invoice rows, party roles, calibrated confidence or our CPU latency.

The [official Ollama deployment guide](https://github.com/zai-org/GLM-OCR/blob/0288f96bb9e78cb439883eaa725eeae90bd177c5/examples/ollama-deploy/README.md) recommends the native vision endpoint and explicitly discusses CPU use. That establishes a documented local path, not a tested integration. Its example uses a mutable model tag; a real experiment must resolve exact decoder/projector/template/engine artifacts, verify provenance and record hashes. A model's small parameter count does not prove low full-pipeline memory or fast CPU processing.

There is a concrete default hazard: [the checked configuration](https://github.com/zai-org/GLM-OCR/blob/0288f96bb9e78cb439883eaa725eeae90bd177c5/glmocr/config.yaml) sets `pipeline.maas.enabled: true` and names an external hosted endpoint. The [README](https://github.com/zai-org/GLM-OCR/blob/0288f96bb9e78cb439883eaa725eeae90bd177c5/README.md) describes that mode as forwarding documents and elsewhere labels disabled MaaS as the default. Treat the actual selected configuration as authoritative. Never copy the quick start into this service. Missing cloud credentials causing an error would not make that an acceptable local architecture.

Recommendation: retain GLM-OCR as a small image/template smoke-test challenger to Qwen3-VL-2B. Use audited local artifacts directly where possible. Run only the better justified direct-image candidate on the full comparison unless a specific complementary failure warrants the second. The current proposal starts with Qwen because its publisher supplies an explicit CPU decoder/projector recipe; this is an integration-risk choice, not an accuracy ranking.

## Grammar-constrained output does not enforce the entire contract

Inspected llama.cpp [89a6a4704c2097f393ae644b0d8ede617e588639 grammar documentation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/grammars/README.md) describes a JSON Schema subset, silently skipped unsupported features, and limited numeric constraints. It also distinguishes converters: Python/JavaScript can fetch external references, while the C++ path differs. The grammar does not automatically communicate the schema's meaning to the model.

Therefore: validate/reject unsupported caller features and references first, describe field meaning in the prompt, compile an internal proposal envelope that permits missing values, and validate projected output with the original schema. Never supply a non-null-only grammar that forces an answer for an absent fact. A schema-valid wrong invoice total remains wrong. These are application requirements inferred from the documented decoder limitations.

## Reuse extraction components without inheriting their assumptions

Docling has a distinct beta [DocumentExtractor API](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/.agents/skills/docling/references/extraction.md) supporting templates and page-wise results. Its [NuExtract model adapter](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/models/extraction/nuextract_transformers_model.py) can resolve/download assets, applies model-specific template formatting, invokes compilation on the project's Python version, and emits an unspecified stop reason. This can save integration work, but it does not supply our full evidence, truncation, packet, row-continuity or confidence contract. Compare its compatibility/cold-start cost with a thin pinned GGUF adapter before reimplementing any model-specific prompt logic. Do not expand the experiment into a new agent framework.

## Document-parsing leaderboards answer a different question

[OmniDocBench at 3b9b0bb6c778fff2a28c9123e2616443f1888296](https://github.com/opendatalab/OmniDocBench/blob/3b9b0bb6c778fff2a28c9123e2616443f1888296/README.md) evaluates document content/structure, including text, tables, formulas and reading order. Its overall score combines recognition/structure measures; it is not exact agreement with a caller's business JSON. A strong score can justify a shortlist, never a claimed invoice-extraction accuracy.

Our next experiment must score the requested values, complete ordered rows and whole documents, preserve wrong/missing/extra values and failures, and evaluate factual evidence against source annotations. Also measure recognition separately: a downstream mapper cannot reliably select a value that recognition lost. Use corrected transcription/layout only as a labeled diagnostic, never as production input in the reported end-to-end score.

No GPU purchase, production accuracy, full dependency-license clearance or no-egress guarantee for a new image follows from this research. Each requires the implementation/evaluation gates in the next-spike plan.
