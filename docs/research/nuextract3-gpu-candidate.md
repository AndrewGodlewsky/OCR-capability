# NuExtract3 and the GPU extraction experiment

Research checked December 2, 2026. This is a candidate assessment, not a model installation, benchmark result, security certification or change to the existing CPU deployment. The owner asked whether allowing GPUs changes the recommendation, then requested pros and cons for NuExtract3 and PaddleOCR-VL-1.6.

**Recommendation:** admit NuExtract3 to a bounded GPU feasibility experiment. It directly targets our document-plus-requested-fields task. Evaluate PaddleOCR-VL-1.6 as a separate reader feeding the same extractor; its [companion assessment](paddleocr-vl-1.6-candidate.md) explains that distinction. Neither model supplies the complete evidence, confidence and completeness contract we need.

## What makes NuExtract3 a stronger candidate

The model accepts images, text or both, plus a typed extraction template, optional instructions and examples. Nested objects and repeated items are represented directly. One checkpoint also supports document-to-Markdown conversion. Its specialization is a better fit for our next accuracy experiment than merely accelerating the existing 2B mapper. This is a design inference, not a measured improvement. [Pinned model card](https://huggingface.co/numind/NuExtract3/blob/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1/README.md).

NuMind describes supervised training followed by reinforcement learning on real and synthetic documents, using Qwen3.5-4B as the base. The reasoning mode can be disabled. This offers a useful controlled test: first assess ordinary extraction, then measure whether bounded reasoning helps the difficult cases enough to justify its cost. [Publisher's training account](https://numind.ai/blog/nuextract-3-release).

The checkpoint LICENSE is Apache-2.0; the inspected inference repository and SDK LICENSE files are MIT. These support the commercial self-hosting direction, subject to their notice and other license conditions. They do not establish terms for every dependency or imply an enterprise support commitment. [Model license](https://huggingface.co/numind/NuExtract3/blob/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1/LICENSE), [repository license](https://github.com/numindai/nuextract/blob/ab9e1a7d22119db76227ed5e1d4ff47f2b448ff9/LICENSE), [SDK license](https://github.com/numindai/nuextract-platform-sdk/blob/ca8f182252609880e5c2e27e9564405b8294fbc3/LICENSE).

## External evidence: promising short documents, weak long packets

The current ExtractBench repository reports these **unified value F1 scores on a 0–100 scale**, with reasoning off:

| Group | Documents in benchmark | NuExtract3 score |
|---|---:|---:|
| Short: at most ten pages | 252 | 86.41 |
| Medium: 11–50 pages | 98 | 77.01 |
| Long: more than 50 pages | 20 | 32.71 |
| All documents | 370 | 81.02 |

The benchmark covers business documents, repeated records and missing values. It is more relevant to our question than an OCR-only leaderboard. However, it is published by LlamaIndex, which also evaluates its own products, and its array scoring is order-insensitive. These are not exact-document success percentages, calibrated confidence, or results on our corpus. [Pinned leaderboard](https://github.com/run-llama/ExtractBench/blob/c07c55ea10e3f480da2cd238e70e069e906425fe/leaderboard.csv), [dataset and scoring](https://huggingface.co/datasets/llamaindex/ExtractBench/blob/cf8568882e56774bc550a58e054d88620176eb27/README.md), [paper](https://arxiv.org/abs/2607.29677).

The NuExtract3 checkpoint's merged August 20 result file still reports an older 82.35 overall score. An open August 26 update titled a shared-32k-budget fairness rerun reports 81.02, matching the inspected benchmark repository. Use the newer repository figures above and preserve this version discrepancy. Do not attach the latest dataset labels to an older run without verifying the run's dataset revision. [Older record](https://huggingface.co/numind/NuExtract3/blob/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1/.eval_results/extractbench.yaml), [update](https://huggingface.co/numind/NuExtract3/discussions/5).

The inspected benchmark provider returns no field citations, drops trailing pages to recover from certain image/context-limit errors, and attempts to repair truncated JSON prefixes. It records some of this recovery metadata, but those behaviors do not satisfy our complete-document publication rules. The score is evidence that extraction merits testing, not evidence of verified source grounding or complete output. The current provider is not proof that every recovery branch was exercised in the published run. [Provider implementation](https://github.com/run-llama/ExtractBench/blob/c07c55ea10e3f480da2cd238e70e069e906425fe/src/extract_bench/inference/providers/extract/nuextract3_extract.py).

NuMind's separate internal benchmark uses about 600 examples, string similarity for textual leaves and exact matches for other types, with a large output budget. Its Markdown preference study also uses a model judge. Those results cannot be compared numerically with our exact-field and complete-ordered-row scores. A hosted judge used by a publisher for evaluation does not mean local inference requires that service. [Publisher's evaluation description](https://huggingface.co/numind/NuExtract3/blob/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1/README.md).

## Schema and evidence limitations we must address

| Concern | Source finding | Required application behavior |
|---|---|---|
| Dynamic schema | NuExtract has a typed template language, not full JSON Schema | Preserve the caller's original schema and reject unsupported conversion |
| Validation rules | Required/nullability, numeric bounds and string lengths are not retained in the template | Independently validate the original rules after generation |
| Unions and dynamic keys | Ambiguous unions and dynamic-key objects have conversion restrictions | State a supported subset; do not silently omit requested fields |
| Field meaning | Names, descriptions and instructions communicate business roles | Preserve descriptions; test seller/customer and invoice/order confusion |
| Literal values | `string` can be abstractive; `verbatim-string` normalizes whitespace | Choose extraction semantics deliberately; retain original source text separately |
| Missing values | Model instructions request null or empty arrays | Treat these as model proposals, not proof that the document lacks a fact |
| Sources and confidence | No verified per-field source/correctness-probability contract in the inspected direct extraction path | Add host-owned evidence checks; retain null probability until calibrated |

Sources: [converter implementation](https://github.com/numindai/nuextract-platform-sdk/blob/ca8f182252609880e5c2e27e9564405b8294fbc3/src/numind/nuextract_utils/template_conversion/json_schema.py), [model types](https://huggingface.co/numind/NuExtract3/blob/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1/TYPES.md), [model task instructions](https://huggingface.co/numind/NuExtract3/blob/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1/task_instructions_structured.txt), [benchmark evidence interface](https://github.com/run-llama/ExtractBench/blob/c07c55ea10e3f480da2cd238e70e069e906425fe/src/extract_bench/inference/providers/extract/nuextract3_extract.py).

Two integration traps deserve explicit tests. First, the card shows a two-value converter return, while the inspected SDK source returns a dictionary including conversion status, annotations and incompatibilities. Pin and test the actual interface. Second, `adapt_json_to_nuextract_template` enables array deduplication in its correction helper. Do not apply that helper to physical invoice rows: identical rows must remain separate and ordered. These are source-review findings; the SDK was not installed or executed. [SDK source](https://github.com/numindai/nuextract-platform-sdk/blob/ca8f182252609880e5c2e27e9564405b8294fbc3/src/numind/nuextract_utils/template_conversion/json_schema.py).

An accepted scalar must retain evidence even when the VLM can visually recover text the OCR missed. Report raw proposals separately from grounded candidates so a deficient verifier does not conceal a real model gain. Conversely, a quote match does not establish the correct business role. Empty arrays, missing pages and generation cutoffs must not be reported as complete results. These are project requirements, not features supplied by the weights.

## GPU, local deployment and privacy

Hub metadata lists 4,539,265,536 BF16 parameters, including stored components beyond the marketing label. Multiplying by two gives about 9.08 GB of parameter data; this is not peak VRAM. Vision inputs, caches, engine workspaces and concurrency add memory. The configuration declares 262,144 positions, while serving examples use explicit smaller limits. Neither number promises a practical whole-packet workload. [Artifact metadata](https://huggingface.co/api/models/numind/NuExtract3/revision/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1), [configuration](https://huggingface.co/numind/NuExtract3/blob/c99dc8f5641b866aa0192b6ea78f84bf9f3535f1/config.json).

A 24 GB GPU is a reasonable **experimental budget**, not a verified requirement or fit guarantee. A bounded 16 GB trial may be possible. Start one job at a time, with explicit image, context and output limits, then measure actual VRAM and document latency. Prefer an initial BF16 baseline when hardware permits; quantify any accuracy change from quantization separately. Official GGUF artifacts exist, but their size alone does not verify runtime compatibility. [GGUF artifacts](https://huggingface.co/numind/NuExtract3-GGUF/tree/28a1aae6288c5d50bdf999ca2e572240966d669b).

Local Transformers and local vLLM paths are documented. An OpenAI-compatible protocol pointed at loopback is not a hosted OpenAI service. The `numind` platform client is a separate hosted API path and must not process our documents. Use only the needed reviewed local functionality. [Local inference examples](https://github.com/numindai/nuextract/blob/ab9e1a7d22119db76227ed5e1d4ff47f2b448ff9/README.md), [platform SDK](https://github.com/numindai/nuextract-platform-sdk/blob/ca8f182252609880e5c2e27e9564405b8294fbc3/README.md).

Provision pinned weights, tokenizer, processor and chat template during explicit setup. Attempt the built-in architecture with remote Python code disabled; the sample `trust_remote_code=True` setting is not an admission decision. No runtime Hub fetches, external image URLs, API credentials or unbounded generation. Audit the selected engine's telemetry/download paths, enforce no egress before imports, and rerun real-model network monitoring with the actual GPU deployment. Existing CPU-container evidence does not certify a changed CUDA/native runtime. The repository's current [privacy boundary](../security/privacy-audit.md) remains the baseline.

## The bounded comparison I recommend

1. Verify one fictional invoice under the pinned offline GPU runtime, including malformed/unsupported schemas, repeated identical rows, absent fields and generation termination.
2. Run NuExtract3 on page images and requested fields. Preserve all raw proposals, page coverage and source-validation outcomes.
3. Hold the model/prompt contract fixed and compare coherent existing-reader text against PaddleOCR-VL-1.6 text/structure; test direct images as a separate representation arm. Preserve boxes and row identities instead of only Markdown.
4. Measure a bounded reasoning retry separately. It must earn its added cost through accuracy, not simply produce a longer explanation.
5. Score the unchanged 24 originals and ten variants, then a supplier/layout holdout reserved before tuning. Keep new reports separate from historical results.

Use exact typed values, wrong extras, complete ordered rows, complete documents, evidence correctness, abstention, latency, peak VRAM/RAM and all timeouts. Report development results separately from unseen layouts. Any future per-field confidence classifier needs calibration on held-out labeled outcomes. No proposed value, model self-rating or agreement check becomes a probability by renaming it.

This research installed no dependencies and ran no inference. GPU memory, local speed, accuracy on our documents and the new runtime's no-egress behavior remain unverified.
