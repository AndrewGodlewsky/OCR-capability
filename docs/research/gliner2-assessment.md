# GLiNER2 assessment for self-hosted document extraction

> This source-research snapshot predates implementation. Actual local installation, pinned artifact hashes and CPU/offline inference results are now recorded in [the spike evaluation](../evaluation.md). Statements below about tests not yet run describe the research stage, not current repository status.

Research date: 2026-12-02. Scope: invoices, shipping documents and packing lists; PDF plus caller-supplied JSON Schema; CPU baseline, optional GPU, no cloud inference. This is source research, not an installed or benchmarked implementation.

**Decision: evaluate GLiNER2 as the text extraction stage, with a separate PDF/OCR/layout pipeline and schema adapter. It is not a complete PDF-to-arbitrary-JSON-Schema engine.** Its useful properties are local inference, configurable semantic fields, and character-level evidence. The main risks for this workload are line-item association, long field values, repeated rows, OCR quality and document-wide relationships. These are engineering inferences from the API and limits below, not measured accuracy claims.

## Versions and checkpoints inspected

Repository source was inspected at [commit 5be80525b648a2fb20246958421b885ae9e49fbb](https://github.com/fastino-ai/GLiNER2/commit/5be80525b648a2fb20246958421b885ae9e49fbb), dated 2026-11-23. Its package version is 2.2.0; [PyPI metadata](https://pypi.org/pypi/gliner2/json) also reports 2.2.0, uploaded 2026-11-20. The commit is newer than the release: do not assume every inspected behavior is in that wheel without checking it.

Current upstream distinguishes GLiNER2 span checkpoints from GLiNER2.5 boundary checkpoints. `AutoExtractor` dispatches between them; `GLiNER2` remains span-only. Newer boundary capabilities must not be attributed to the two older checkpoints evaluated here. [Repository README](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/README.md)

| Checkpoint | Snapshot inspected | Encoder | Parameter metadata |
| --- | --- | --- | --- |
| `fastino/gliner2-base-v1` | `f9634218e53580c56edf0de97ca1a7d3f1c2354e` | `microsoft/deberta-v3-base` | 208,476,821 FP32 values |
| `fastino/gliner2-large-v1` | `d7aa8a2850d175a9227ff80358ea380723d03ad2` | `microsoft/deberta-v3-large` | 486,444,053 FP32 values |

Encoder identities come from the [base config](https://huggingface.co/fastino/gliner2-base-v1/blob/f9634218e53580c56edf0de97ca1a7d3f1c2354e/config.json) and [large config](https://huggingface.co/fastino/gliner2-large-v1/blob/d7aa8a2850d175a9227ff80358ea380723d03ad2/config.json). Counts come from first-party [base model API](https://huggingface.co/api/models/fastino/gliner2-base-v1) and [large model API](https://huggingface.co/api/models/fastino/gliner2-large-v1), read on the research date. They imply approximately 0.834 GB and 1.946 GB of FP32 tensor storage, excluding runtime overhead. These are arithmetic estimates, not process RAM requirements. README estimates of 205M/340M and the large card's copied 205M introduction disagree with this metadata; avoid using those estimates for sizing.

## License findings

| Component | Evidence | Assessment |
| --- | --- | --- |
| GLiNER2 repository code | [Repository LICENSE](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/LICENSE) | Apache-2.0 |
| Base-v1 checkpoint | [Pinned model card](https://huggingface.co/fastino/gliner2-base-v1/blob/f9634218e53580c56edf0de97ca1a7d3f1c2354e/README.md) | Model card declares Apache-2.0 |
| Large-v1 checkpoint | [Pinned model card](https://huggingface.co/fastino/gliner2-large-v1/blob/d7aa8a2850d175a9227ff80358ea380723d03ad2/README.md) | Model card declares Apache-2.0 |
| Underlying encoders | Microsoft [base](https://huggingface.co/microsoft/deberta-v3-base) and [large](https://huggingface.co/microsoft/deberta-v3-large) cards; [DeBERTa license](https://github.com/microsoft/DeBERTa/blob/master/LICENSE) | MIT |
| Core inference libraries | [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE), [NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt), [Transformers](https://github.com/huggingface/transformers/blob/main/LICENSE), [PEFT](https://github.com/huggingface/peft/blob/main/LICENSE), [safetensors](https://github.com/huggingface/safetensors/blob/main/LICENSE) | PyTorch BSD-style; NumPy BSD-3-Clause; other three Apache-2.0, at inspected upstream heads |

These published terms support commercial self-hosting; no noncommercial restriction was found in the inspected code/model declarations. Code and weight licenses were checked separately. Neither model repository's file listing contained a standalone LICENSE file: preserve the pinned cards and license declarations with the artifact, rather than claiming a separate weights license file exists. [Base files](https://huggingface.co/fastino/gliner2-base-v1/tree/f9634218e53580c56edf0de97ca1a7d3f1c2354e), [large files](https://huggingface.co/fastino/gliner2-large-v1/tree/d7aa8a2850d175a9227ff80358ea380723d03ad2)

Apache redistribution requires supplying the license, retaining applicable attribution notices, marking modified files, and carrying NOTICE content if provided; it includes patent terms and warranty exclusions. MIT requires preserving its copyright and permission notice. This is a technical license inventory, not a complete approval of a future distribution. [Apache terms](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/LICENSE), [MIT terms](https://github.com/microsoft/DeBERTa/blob/master/LICENSE)

**Not verified:** every resolved wheel and transitive license, bundled native libraries, GPU/CUDA redistribution terms, optional acceleration libraries, training-data provenance/rights and any later model revisions. Perform the final inventory against the actual locked deployment artifacts. No dependency stack was installed for this review.

## API and evidence contract

The public local methods accept text strings. `extract_entities`, `extract_json`, `extract_relations` and generic `extract` offer `include_spans=True` and `include_confidence=True`. Extracted values can carry `text`, `confidence`, `start`, and `end`; `[start,end)` indexes the original input string. Structures return named lists of records. Relations return head/tail pairs, or head/tail evidence objects when metadata is requested. Confidence on span extraction is a sigmoid score; it is not a validated probability that a business field is correct. Choice fields may carry a label score without a text span. [Runtime implementation](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/inference/runtime.py)

Inference: retain these offsets in a separate provenance object, map them through the PDF/OCR text index to page and bounding boxes, and calibrate thresholds against labeled documents. GLiNER2 does not provide PDF coordinates merely by returning text offsets. Missing scalar fields may be `None`, lists may be empty, and absent records can yield an empty result; the adapter must normalize this before JSON Schema validation. [Structured output code](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/inference/runtime.py)

## JSON Schema, nesting and tables

The public schema is a GLiNER2-specific structure, not the JSON Schema standard. Its field types are `str` and `list`, with descriptions, choice labels, thresholds and optional record metadata. There is no recursive object field definition or native standard `properties`/`items`/`$ref`/`oneOf` contract in the validated input model. Unknown keys are forbidden. [Schema input definitions](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/inference/schema_model.py)

Inference: accept a documented JSON Schema subset, compile leaf fields into extraction tasks, then assemble nested output, convert dates/numbers/currencies, resolve associations and run a real JSON Schema validator. Unsupported schemas should fail explicitly rather than being silently flattened. A `list` of strings is not a native nested array of arbitrary objects.

Repeated flat records are supported, but the older span architecture's count head has 20 outputs and decoding takes its argmax: **0–19 record/relation instances per schema task per window**. This does not mean a 19-entity limit, because entity fields use a different list decoding path. Both selected checkpoints have **`max_width=8`**, limiting any extracted span to eight tokens from the active word splitter (whitespace by default), not eight subword tokens. Longer addresses/descriptions need another strategy. [Span model](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/models/span/model.py), [count decoding](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/inference/runtime.py), checkpoint configs above.

Inference: invoices and packing lists require a separate table/row segmentation stage; preserve row identity and feed coherent row groups to extraction. Neither plain text extraction nor a list of predicted records proves correct quantity/price/SKU association. Current documentation recommends GLiNER2.5 record mode for repeated-instance identity, but those boundary checkpoints require their own quality and license assessment. [Structured extraction tutorial](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/tutorial/3-json_extraction.md)

## Context and truncation

Both checkpoint encoder configs contain `max_position_embeddings=512` and relative-position settings with `position_biased_input=false`. This does **not** establish that the GLiNER2 API silently truncates inputs to 512 tokens. Current preprocessing defaults `max_len=None`; an explicit `max_len` truncates text by word tokens before schema encoding. Schema tokens and subword expansion also consume encoded sequence length. Do not equate words, subwords and characters, or assume an unlimited reliable context. [Base encoder config](https://huggingface.co/fastino/gliner2-base-v1/blob/f9634218e53580c56edf0de97ca1a7d3f1c2354e/encoder_config/config.json), [large encoder config](https://huggingface.co/fastino/gliner2-large-v1/blob/d7aa8a2850d175a9227ff80358ea380723d03ad2/encoder_config/config.json), [processor](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/processor.py)

Explicit `extract_long` and task-specific `*_long` APIs scan overlapping word windows, defaulting to 384 words with overlap 64. They remap spans to global offsets and merge duplicate predictions. Relations require both ends in one chunk; overlap does not create document-wide reasoning. [Long-context guide](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/tutorial/12-long_context.md), [chunk merge code](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/inference/chunking.py)

Inference: prefer page/section/row-aware windows, retain global offsets and explicitly report coverage. Never use truncation as a successful full-document result. Calibrate the tested maximum encoded length and field/schema count on the actual CPU deployment.

## CPU, optional GPU and offline deployment

The current package separates a torch-free base install from `gliner2[local]`. Local dependencies include NumPy, PEFT, safetensors, PyTorch and Transformers; base dependencies include Pydantic, requests, tqdm and urllib3. Python >=3.10 is declared. The inspected source ranges include PyTorch >=2.1,<3 and Transformers >=4.43,<6; use a tested lock, not these broad bounds as a production promise. [Packaging metadata](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/pyproject.toml)

Start with base-v1, standard attention and FP32 CPU inference. The loader accepts `map_location="cpu"` or `"cuda"`; the misleading `quantize=True` option converts to FP16, not INT8. Optional compilation/attention acceleration is not needed for the baseline. No CPU latency, GPU speedup or peak RAM figure was verified. [Loader implementation](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/models/span/model.py)

The loader resolves local directories and accepts Hub options including `revision` and `local_files_only`; it loads safetensors first. Bundle the checkpoint's weights, config, `encoder_config/config.json`, tokenizer JSON/config/special tokens and vocabulary files. With embedded encoder config, the encoder is instantiated from config rather than separately fetching Microsoft weights. [Checkpoint loading](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/models/loading.py), [base model implementation](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/models/base.py)

**Loader caveat:** inspected span loading does not forward the Hub `revision`/`local_files_only` options to `load_extractor_tokenizer`, whose helper calls `AutoTokenizer.from_pretrained(repo_or_dir)` directly. Use a complete pinned local directory, not merely a Hub model ID plus a revision. This avoids tokenizer/weight revision drift and unintended tokenizer fetches. [Tokenizer helper](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/gliner2/models/base.py)

Set `HF_HUB_OFFLINE=1` and `HF_HUB_DISABLE_TELEMETRY=1` before imports; the former disables Hub HTTP calls and the latter disables Hugging Face telemetry. Package dependencies/models during a controlled build, then test startup and extraction with egress denied. Do not instantiate `API`/`GLiNER2API` for this deployment: those are hosted clients. Offline behavior still needs runtime verification. [Hugging Face environment variables](https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables), [local versus API entry points](https://github.com/fastino-ai/GLiNER2/blob/5be80525b648a2fb20246958421b885ae9e49fbb/README.md)

## Evaluation required before selection

Proposed acceptance work, not results:

- Measure header-field exact match, normalized numeric/date accuracy, missing-field handling and erroneous-field rate across all three document families.
- Score line-item row association separately from field detection, including >19 rows, repeated SKUs, continuation pages and descriptions exceeding eight words.
- Include scans, rotated/noisy OCR, multilingual documents if in scope, and mixed text/image PDFs; record OCR and extraction failures separately.
- Validate provenance against original text and page boxes; test chunk boundaries and duplicate values.
- Measure CPU p50/p95 latency, throughput, peak RAM and cold startup by page count/schema size; compare optional GPU only if the CPU baseline misses requirements.
- Verify true offline execution, pinned dependencies/model snapshots, license artifacts and deterministic schema validation.

This research installed nothing, downloaded no model weights and ran no extraction. It establishes feasibility and source-level limitations; production document accuracy remains unmeasured.
