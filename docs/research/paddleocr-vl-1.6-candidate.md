# PaddleOCR-VL-1.6 candidate assessment

Researched December 2, 2026 for the owner and implementers choosing the next local invoice, shipping-document and packing-list experiment. This note assesses public source evidence; no packages or weights were installed and no inference was run. It supplements the [local-model research](next-spike-local-models.md) and the repository's [intent](../../intent.md).

**Recommendation:** evaluate the complete PaddleOCR-VL-1.6 parser as a separate recognition/layout arm, feeding the same semantic mapper used for the Docling comparison. Its compact model, layout geometry and table recognition make it relevant to the observed failures. CPU operation is documented, but practical CPU latency, peak memory, dynamic business-field accuracy and containment remain unmeasured. Do not substitute its document JSON for the caller's requested business JSON.

## Exact model and provenance

The 1.6 model retains a native-resolution vision encoder, adaptive MLP connector and ERNIE-4.5-0.3B language model. The complete system pairs it with unchanged PP-DocLayoutV3; the upgrade focuses on data refinement and progressive CPT/SFT/RL training rather than a larger architecture. [Technical report, section 2](https://arxiv.org/html/2606.03264v1#S2).

| Artifact inspected | Revision or value |
|---|---|
| PaddleOCR source/documentation | `dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf` |
| PaddleX source/configuration | `3ea596013bb90ae001ee4aa706814559a3432e3e` |
| `PaddlePaddle/PaddleOCR-VL-1.6` | `132c45f52c0a26ed5a6b2f6bd8e3985794cc27dd` |
| VLM stored parameters reported by Hub | 958,588,736 BF16 parameters; marketed as 0.9B |
| VLM `model.safetensors` storage | 1,917,255,968 bytes; excludes auxiliary weights and runtime overhead |
| Text configuration | 18 layers, hidden size 1,024, 131,072 maximum positions |
| Vision configuration | 27 layers, hidden size 1,152, patch size 14 |

Parameter and file counts come from [Hub metadata](https://huggingface.co/api/models/PaddlePaddle/PaddleOCR-VL-1.6/revision/132c45f52c0a26ed5a6b2f6bd8e3985794cc27dd) and its [file tree](https://huggingface.co/api/models/PaddlePaddle/PaddleOCR-VL-1.6/tree/132c45f52c0a26ed5a6b2f6bd8e3985794cc27dd), not a local tensor count or checksum. Layer/context values are from the [pinned configuration](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6/blob/132c45f52c0a26ed5a6b2f6bd8e3985794cc27dd/config.json). Context capacity does not establish a safe document size or completed output budget. These independently inspected source heads are provenance records, not a tested compatible dependency lock.

PaddleOCR 3.6.0 introduced 1.6 on May 28, 2026; the inspected release page also lists 3.7.0. Pin package versions and configuration explicitly instead of accepting the examples' upgrade commands or `latest` image tags. [Release history](https://github.com/PaddlePaddle/PaddleOCR/releases).

## Licenses and required assets

PaddleOCR code and PaddleX code have Apache-2.0 licenses. The actual VLM repository includes an Apache-2.0 `LICENSE`, consistent with its model-card metadata. These are separate checks, not an inference that a code license automatically covers weights. [PaddleOCR license](https://github.com/PaddlePaddle/PaddleOCR/blob/dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf/LICENSE), [PaddleX license](https://github.com/PaddlePaddle/PaddleX/blob/3ea596013bb90ae001ee4aa706814559a3432e3e/LICENSE), [VLM license](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6/blob/132c45f52c0a26ed5a6b2f6bd8e3985794cc27dd/LICENSE).

| Pipeline asset | Requirement and license evidence |
|---|---|
| PP-DocLayoutV3 | Required for the complete parser. Publisher card declares Apache-2.0; Paddle snapshot `241f8bdfc77a7c7bee915a5057aaee58c235a8d3`. [Card](https://huggingface.co/PaddlePaddle/PP-DocLayoutV3/blob/241f8bdfc77a7c7bee915a5057aaee58c235a8d3/README.md). |
| PP-DocLayoutV3 safetensors | Alternative Transformers package, not an extra model to load alongside Paddle weights. Snapshot `e4f489dc536556fc1be02b973ba06756e0d4a2ac`, Apache-2.0 metadata, 33,288,957 stored parameters. [Metadata](https://huggingface.co/api/models/PaddlePaddle/PP-DocLayoutV3_safetensors/revision/e4f489dc536556fc1be02b973ba06756e0d4a2ac). |
| PP-LCNet_x1_0_doc_ori | Optional orientation preprocessing. Apache-2.0 publisher metadata, snapshot `d3b95a6dff5fe8a94f2748e12b61cb26818a0df8`. [Card](https://huggingface.co/PaddlePaddle/PP-LCNet_x1_0_doc_ori/blob/d3b95a6dff5fe8a94f2748e12b61cb26818a0df8/README.md). |
| UVDoc | Optional unwarping. Apache-2.0 publisher metadata, snapshot `16c3f0ea9c2f0c6a57e24160f7eeaa7574613fa3`. [Card](https://huggingface.co/PaddlePaddle/UVDoc/blob/16c3f0ea9c2f0c6a57e24160f7eeaa7574613fa3/README.md). |

The inspected Paddle-format auxiliary snapshots expose license metadata but no standalone `LICENSE` file. Retain the publisher declarations and review the final distributed bundle, dependencies and notices. This research does not clear every dependency or training-data right.

The pinned configuration disables document preprocessing, chart recognition and seal recognition by default. Enabling preprocessing can activate both auxiliary models. It uses layout threshold 0.3, merges layout blocks, and excludes headers, footers, numbers and aside text from Markdown. Preserve raw parsing JSON and inspect filtering: invoice identifiers and party details can occur in those regions. [Exact pipeline configuration](https://github.com/PaddlePaddle/PaddleX/blob/3ea596013bb90ae001ee4aa706814559a3432e3e/paddlex/configs/pipelines/PaddleOCR-VL-1.6.yaml).

## What the output can establish

The API accepts images/PDFs and produces document parsing JSON/Markdown. The tutorial explicitly warns that running the VLM alone is not equivalent to the complete layout-plus-recognition pipeline and can produce excessive hallucination or fail to reproduce reported results. [Usage guide](https://github.com/PaddlePaddle/PaddleOCR/blob/dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf/docs/version3.x/pipeline_usage/PaddleOCR-VL.en.md).

The pipeline selects task prompts such as `OCR:`, `Table Recognition:` and `Spotting:` from region labels, and converts recognized table output into HTML. This is a document conversion interface; the inspected implementation does not enforce an arbitrary caller JSON Schema or select business roles such as seller versus consignee. A semantic selection and validation stage is still necessary. [Pipeline implementation](https://github.com/PaddlePaddle/PaddleX/blob/3ea596013bb90ae001ee4aa706814559a3432e3e/paddlex/inference/pipelines/paddleocr_vl/pipeline.py).

Serialized results contain region content, label, bounding box, block ID/order and optional polygon/quad information. This gives useful localization, but a table-region box is not evidence for every individual cell or character. Preserve original page/crop transforms and row identity before converting into the existing evidence contract. [Result serialization](https://github.com/PaddlePaddle/PaddleX/blob/3ea596013bb90ae001ee4aa706814559a3432e3e/paddlex/inference/pipelines/paddleocr_vl/result.py).

Text spotting parses generated coordinates on a 0–1000 scale into image-space quadrilaterals. Its returned record contains `rec_polys` and `rec_texts`, with no recognition-score field. It also has a fallback coordinate parser. Record malformed/truncated responses before accepting postprocessed output; localization is itself a prediction. [Spotting postprocessor](https://github.com/PaddlePaddle/PaddleX/blob/3ea596013bb90ae001ee4aa706814559a3432e3e/paddlex/inference/pipelines/paddleocr_vl/utils.py).

No inspected source establishes calibrated business-field correctness or complete-table confidence. Layout scores, token probabilities and a valid output shape cannot supply that missing evidence. Keep semantic score/probability unavailable, `payload: null`, competing interpretations visible, and completeness explicitly unverified until the project's independent checks justify stronger claims.

## Hardware evidence and offline boundary

Current official documentation supports x64 CPU manual installation and a CPU device setting. GPU deployment has backend-specific CUDA/compute-capability requirements; the guide warns of timeout/OOM risk for vLLM on T4/V100 and gives RTX 3060 tuning. It supplies offline NVIDIA images, but their quoted 10/15 GB sizes are image storage, not RAM/VRAM requirements. No universal 1.6 VRAM minimum or reproducible CPU throughput was established here. [Pinned hardware guide](https://github.com/PaddlePaddle/PaddleOCR/blob/dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf/docs/version3.x/pipeline_usage/PaddleOCR-VL.en.md).

The model-card Transformers example chooses CPU when CUDA is unavailable and loads BF16 weights. That is an advertised execution path, not evidence that this Windows host or the existing four-CPU, 6 GiB container meets the time budget. Its example uses 512 new tokens; dense tables require explicit truncation detection and separately measured budgets. [Pinned model card](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6/blob/132c45f52c0a26ed5a6b2f6bd8e3985794cc27dd/README.md).

The runtime is not offline merely because inference is local. PaddleX's model manager performs host connectivity checks using HTTP HEAD and can download/fall back among Hugging Face, AIStudio, ModelScope and BOS. The switch `PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True` skips connectivity checks; it does not disable download paths. [Model manager](https://github.com/PaddlePaddle/PaddleX/blob/3ea596013bb90ae001ee4aa706814559a3432e3e/paddlex/inference/utils/official_models.py), [environment flags](https://github.com/PaddlePaddle/PaddleX/blob/3ea596013bb90ae001ee4aa706814559a3432e3e/paddlex/utils/flags.py).

Provision every selected weight, tokenizer, processor, configuration and dependency during explicit setup. Pass local model directories and local input bytes, refuse missing assets, strip secrets and keep the enforced Docker egress boundary before Python imports. The VLM repository contains custom Python files and `auto_map` entries; audit the chosen loader and those files if used. Pinning local custom code does not make it harmless. Hosted API SDKs and remote sample URLs are separate paths and must stay outside the worker. No full telemetry/dependency/native-call audit was performed; absence of such an audit must not become a claim of no telemetry.

## Published performance and remaining weaknesses

The publisher reports 96.33 overall on OmniDocBench v1.6, table TEDS 94.76, table-structure TEDS 97.11 and 93.19 overall on Real5. [Model card results](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6/blob/132c45f52c0a26ed5a6b2f6bd8e3985794cc27dd/README.md).

OmniDocBench v1.6 adds adaptive element matching and a 296-page hard subset. Its scores combine text/edit similarity, table tree similarity and formula metrics. Real5 derives five acquisition conditions from OmniDocBench documents, retaining corresponding labels. Hard-table, chart, spotting and seal evaluations also include in-house sets. These scores are not exact invoice-field accuracy, independent supplier holdouts, full ordered-row correctness or calibrated acceptance rates. [Evaluation methodology](https://arxiv.org/html/2606.03264v1#S5).

Two practical limits deserve explicit testing:

- Official issue [#18079](https://github.com/PaddlePaddle/PaddleOCR/issues/18079), open when checked, reports hangs on blurry/dense images under 1.6. A collaborator recommends generation/resolution limits and an outer timeout. This is a reported failure, not a reproduced local defect or a proven fix.
- PaddleX's [release history](https://github.com/PaddlePaddle/PaddleX/releases) records a repair for Transformers inference unexpectedly requiring PaddlePaddle. Backend/package compatibility changes over time; an independent lock and image are necessary before claiming a working route.

Our inference: the strongest potential gain is better text/table reconstruction and physical layout under distortions. Remaining work includes seller/buyer/consignee role assignment, contradictory identifiers, packet selection, repeated and continuation rows, source verification and abstention. A better parser may improve the mapper's inputs without resolving those semantic errors.

## Bounded experiment

Keep the existing baseline and frozen results intact. For the owner's GPU question, start a separately identified full-parser GPU arm using pinned local assets and the same downstream mapper/schema/projection as its Docling control. The [NuExtract3 assessment](nuextract3-gpu-candidate.md) describes the proposed shared extractor. Record device, precision and concurrency. First measure cold/warm latency, peak VRAM/RSS, timeout/OOM behavior, input/output budgets and offline loading on synthetic pages. A missing-asset test must fail without fetching. CPU support can be tested as a separate portability arm; it is not evidence of practical speed in the current container.

Evaluate original and stress-variant groups separately, preserving failures. Score recognition, geometry/evidence, typed fields, complete ordered rows, whole tables/documents and unsupported values. Inspect both raw parser output and projected business JSON so parser improvements cannot hide mapper mistakes. Do not tune frozen labels or call the observed corpus a holdout. New supplier/layout holdouts and the real-model containment audit remain release gates.

Verified in this research: first-party model/configuration/license metadata, pipeline source, CPU documentation, benchmark methodology and an open failure report. Unverified: installed compatibility, local quality, practical RAM/VRAM and latency, full privacy behavior, calibrated confidence and acceptance safety.
