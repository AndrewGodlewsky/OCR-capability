# Spike 2 semantic artifact admission evidence

Research checked December 2, 2026 for Task 1 of the [layout/semantic plan](../superpowers/plans/2026-12-02-layout-semantic-spike.md). This note supplements [the model shortlist](next-spike-local-models.md). It identifies public artifacts and source-supported execution paths; it does not record a successful local model load, inference, memory measurement, or containment audit.

**Recommendation:** allow the exact NuExtract2B and Qwen3-VL2B bundles below into explicit setup and isolated CPU smoke testing. The NuExtract card's conflicting base-model frontmatter is a metadata defect: the exact decoder and projector independently embed the same Qwen2-VL-2B identity as the original checkpoint's configuration and publisher prose. Keep that defect visible. Neither model is operationally admitted until full-file hashes, prompt behavior, image use, resource limits, termination reporting, and containment pass locally.

## Publisher hashes and exact filenames

The SHA-256 values below are the publisher-hosted Hub tree's **LFS `oid`**, obtained independently of any local model download. They are not Git blob IDs or Xet hashes. Local setup must hash the complete received files against them before loading. URLs must use the exact revision and filename, never `main` or an inferred similarly named conversion.

| Publisher repository / revision | Exact file | Bytes | Publisher LFS SHA-256 |
|---|---|---:|---|
| `numind/NuExtract-2.0-2B-GGUF` / `d038fea37fabeac3b790964dd3d2a5061dcbb110` | `NuExtract-2.0-2B-Q8_0.gguf` | 1,646,575,904 | `764403bd8a6ac12f594f697f9e8690611acda18b20bfde547a24aac9e25c5531` |
| Same NuExtract revision | `mmproj-BF16.gguf` | 1,334,666,560 | `1dfecc4a9a2ed38443a746df8d5a120d8240bef3dfd535d462548c43a366a8fc` |
| `Qwen/Qwen3-VL-2B-Instruct-GGUF` / `52d6c8ffea26cc873ac5ad116f8631268d7eb503` | `Qwen3VL-2B-Instruct-Q8_0.gguf` | 1,834,427,424 | `1e8db19207c8ce0733ddd78c2eff8a9e22c27c82f4443df94c25792ed8fe04f2` |
| Same Qwen revision | `mmproj-Qwen3VL-2B-Instruct-F16.gguf` | 819,394,848 | `c3d5afbef5287953acd57b4043d2269456e5761a4eaccb3b71b062996970aea5` |

Sources: [NuExtract pinned tree API](https://huggingface.co/api/models/numind/NuExtract-2.0-2B-GGUF/tree/d038fea37fabeac3b790964dd3d2a5061dcbb110), [Qwen pinned tree API](https://huggingface.co/api/models/Qwen/Qwen3-VL-2B-Instruct-GGUF/tree/52d6c8ffea26cc873ac5ad116f8631268d7eb503).

For a later, separately identified quantization arm, Qwen's `mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf` has 445,053,216 bytes and LFS SHA-256 `f9a68fabba69c3b81e153367b2c7521030b0fa8bb0de400c9599c8e6725f9c82`. It is not the selected FP16 projector. The selected pairs occupy 2,981,242,464 and 2,653,822,272 bytes respectively; these sums are storage, not peak RAM.

## NuExtract base identity and license discrepancy

The [pinned GGUF card](https://huggingface.co/numind/NuExtract-2.0-2B-GGUF/blob/d038fea37fabeac3b790964dd3d2a5061dcbb110/README.md) names `Qwen/Qwen2.5-VL-8B-Instruct` in frontmatter. Its body instead identifies Qwen2-VL-2B and explicitly explains the 2B choice as commercially usable. The [original checkpoint card](https://huggingface.co/numind/NuExtract-2.0-2B/blob/5eb4a99746edc2ac44900f56a5c9431d3c03b16d/README.md) agrees with the body, and its [configuration](https://huggingface.co/numind/NuExtract-2.0-2B/blob/5eb4a99746edc2ac44900f56a5c9431d3c03b16d/config.json) specifies `Qwen2VLForConditionalGeneration`, 28 layers, embedding width 1536, 12 attention heads and two KV heads.

Bounded HTTP range reads of the exact GGUF files provided stronger evidence than their names:

| Embedded metadata | Q8 decoder | BF16 projector |
|---|---|---|
| Architecture | `qwen2vl` | `clip`, projector `qwen2vl_merger` |
| Base model | `Qwen2 VL 2B Instruct` | `Qwen2 VL 2B Instruct` |
| Base repository | `https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct` | Same |
| License | `mit` | `mit` |
| Decoder width / projector output | 1536 | 1536 |

The decoder's 28 layers, 12 attention heads and two KV heads agree with the original 2B configuration. Its `general.size_label` is `1.5B`; the separate projector is labeled `665M`, so the decoder label alone is not evidence of a different full multimodal family. Evidence comes directly from the [pinned decoder bytes](https://huggingface.co/numind/NuExtract-2.0-2B-GGUF/resolve/d038fea37fabeac3b790964dd3d2a5061dcbb110/NuExtract-2.0-2B-Q8_0.gguf) and [pinned projector bytes](https://huggingface.co/numind/NuExtract-2.0-2B-GGUF/resolve/d038fea37fabeac3b790964dd3d2a5061dcbb110/mmproj-BF16.gguf), interpreted as GGUF v3 metadata.

The consistent artifact metadata, original configuration and explicit publisher statement support treating the frontmatter as erroneous for this narrow experiment. They do not establish the exact original fine-tune revision, conversion command, training corpus, or a reproducible training chain. Preserve those limits as publisher-asserted provenance; do not infer that the 4B research-licensed model is an interchangeable substitute.

NuExtract's publisher marks these weights MIT; the upstream Qwen2-VL-2B-Instruct has a full [Apache-2.0 license at revision `1860c46f12b7449d0f5b426a7474ab715342bc65`](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct/blob/1860c46f12b7449d0f5b426a7474ab715342bc65/LICENSE). Those declarations support commercial experimentation with applicable notices retained. The inspected NuExtract snapshots have no standalone model `LICENSE` file; retain the model card and embedded declarations, and distinguish them from the separate [NuMind utility-code MIT license](https://github.com/numindai/nuextract/blob/ab9e1a7d22119db76227ed5e1d4ff47f2b448ff9/LICENSE). Code licensing is not proof of weight provenance.

## Qwen identity and license

The [pinned Qwen GGUF card](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/blob/52d6c8ffea26cc873ac5ad116f8631268d7eb503/README.md) consistently identifies `Qwen/Qwen3-VL-2B-Instruct` and Apache-2.0. The [original checkpoint card](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct/blob/89644892e4d85e24eaac8bacfd4f463576704203/README.md) agrees. Both selected GGUF files embed `apache-2.0`; the decoder architecture is `qwen3vl` and projector type is `qwen3vl_merger`. Decoder embedding width and projector output are both 2048. This is metadata agreement, not a runtime pairing test.

Neither inspected Qwen model snapshot contains a standalone `LICENSE` file; the publisher's model-card declarations are the checkpoint evidence. Retain those declarations and the Apache-2.0 text, while recording the separate [reference-code license](https://github.com/QwenLM/Qwen3-VL/blob/96588727e44c78b25ba03ea03b8e12f7e64fd0da/LICENSE). Do not cite a nonexistent model `/LICENSE` URL as if inspected.

## Prompt identity is a separate pinned input

NuExtract requires its typed template, not arbitrary JSON Schema. For a no-example, text-only call, the original tokenizer at `5eb4a99746edc2ac44900f56a5c9431d3c03b16d` renders the following sequence. Replace the two placeholders with the typed JSON template string and trimmed source text; all displayed line boundaries are literal newlines, including the final assistant newline:

```text
<|im_start|>system
You are NuExtract, an information extraction tool created by NuMind.<|im_end|>
<|im_start|>user
# Template:
{typed JSON template}
# Context:
{source text}<|im_end|>
<|im_start|>assistant
```

Source: [original tokenizer configuration](https://huggingface.co/numind/NuExtract-2.0-2B/blob/5eb4a99746edc2ac44900f56a5c9431d3c03b16d/tokenizer_config.json). This is an explicit original-checkpoint-template arm if used with the GGUF. Its EOS token is `<|im_end|>` / ID 151645. Send the already formatted string to native `/completion`, avoiding a second chat-template application. Preserve JSON field descriptions through an explicit reviewed mapping to the typed-template/input contract.

**The original tokenizer template and embedded GGUF template are different.** The embedded older template also includes the NuExtract system instruction and `# Template` / `# Context` sections, but its whitespace and final assistant suffix differ. The publisher's GGUF example manually adds `# Template` in a chat message and omits `# Context`; it therefore does not prove equivalence to either full extraction template. Choose and test one exact rendering, store its hash in the experiment, and retain a small expected-rendering fixture. Do not silently switch to generic helpful-assistant chat or claim template equivalence.

| Bytes hashed | SHA-256 | Evidence status |
|---|---|---|
| NuExtract original `tokenizer_config.json` raw file | `ef1492431aa0b1b10a631d6884fe921ccb7831f85e48d67d3979422515f07a5f` | Locally computed from pinned publisher file |
| Original NuExtract `chat_template` string, UTF-8 | `5c60d7b191e5441e0918e2d513ce400f4c6fa628aa83f7cf7a4f668262a9edc5` | Locally computed decoded-string hash |
| Embedded NuExtract GGUF `tokenizer.chat_template`, UTF-8 | `4bcb4dc8031574ad5a38d5982b492b33672f4b9047ad6228201df9552549d9b4` | Locally computed decoded-string hash |
| Embedded Qwen GGUF `tokenizer.chat_template`, UTF-8 | `3636d0f0bd6bef02654cdffdc447b79cb2cef8ab02cc75267345946291a489e4` | Locally computed decoded-string hash |

These small-file/string hashes are derived observations, unlike the independently published LFS hashes above. Full GGUF verification covers its embedded tokenizer and template. A sidecar override needs its own hash. Image templates additionally require the engine's actual image preprocessing/token insertion; a literal image marker alone is not evidence that pixels were consumed.

## Pinned engine source and CPU build

Use llama.cpp commit `89a6a4704c2097f393ae644b0d8ede617e588639`, an immutable source commit, not a claim of a named binary release. Its [commit record](https://github.com/ggml-org/llama.cpp/commit/89a6a4704c2097f393ae644b0d8ede617e588639) is dated December 2, 2026. Setup can retrieve the [commit-addressed source archive](https://github.com/ggml-org/llama.cpp/archive/89a6a4704c2097f393ae644b0d8ede617e588639.tar.gz); record archive digest, compiler/toolchain, configuration, built binaries/native libraries and image digest independently. A commit URL is not a publisher-supplied SHA-256 of an archive or binary.

The pin contains [Qwen2-VL decoder implementation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/src/models/qwen2vl.cpp), [Qwen2-VL vision implementation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/mtmd/models/qwen2vl.cpp), [Qwen3-VL decoder implementation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/src/models/qwen3vl.cpp) and [Qwen3-VL vision implementation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/mtmd/models/qwen3vl.cpp). This supports architectural compatibility; it does not demonstrate that the selected bytes load and infer correctly.

A bounded Linux CPU build configuration can use:

```sh
cmake -S /src/llama.cpp -B /build/llama \
  -DCMAKE_BUILD_TYPE=Release \
  -DGGML_CPU=ON -DGGML_NATIVE=OFF -DGGML_BLAS=OFF \
  -DGGML_CUDA=OFF -DGGML_METAL=OFF -DGGML_VULKAN=OFF \
  -DGGML_RPC=OFF -DGGML_BACKEND_DL=OFF \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
  -DLLAMA_BUILD_TOOLS=ON -DLLAMA_BUILD_SERVER=ON \
  -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF \
  -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_CONNECT=OFF \
  -DLLAMA_OPENSSL=OFF -DLLAMA_SUBPROCESS=OFF
cmake --build /build/llama --config Release \
  --target llama-server llama-mtmd-cli llama-tokenize --parallel 4
```

This is a source-supported build proposal, not a tested build receipt. Verify that the build succeeds without setup-time surprise fetching and inventory actual linked dependencies. Options come from [root CMake](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/CMakeLists.txt), [GGML CMake](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/ggml/CMakeLists.txt), and [tool targets](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/CMakeLists.txt). Runtime CPU placement uses local `-m`, local `--mmproj`, `--gpu-layers 0`, and `--no-mmproj-offload`, as supported by the [multimodal documentation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/docs/multimodal.md).

**Do not use `-DLLAMA_CURL=OFF` as an egress claim.** That option is deprecated at this pin. `LLAMA_OPENSSL=OFF` disables HTTPS support, not plain HTTP or sockets; [common CMake](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/common/CMakeLists.txt) still builds `download.cpp`. Enforced network denial, a credential-free environment, verified local assets and rejection of model/image URLs remain required. Any local server must stay unpublished in the owned network namespace, with its loopback transport explicitly admitted and audited.

## Actual token counts and trustworthy termination

| Interface at the pinned source | Available evidence | Consequence |
|---|---|---|
| `llama-tokenize` | Vocabulary-only text tokenization; raw token IDs and optional count | Count the fully formatted text prompt with matching special-token settings. It does not count image embeddings. |
| `llama-mtmd-cli` | Multimodal input and timing logs | Its generation loop exits on EOG or token limit and returns success for both. A zero exit code or valid JSON does not prove normal termination. |
| Native server `/completion` | `stop_type` (`eos`, `limit`, `word`, `none`), `truncated`, `tokens_evaluated`, `tokens_predicted`, `tokens_cached`, `timings`; optional generated IDs | Retain raw metadata. Treat limit, truncation, missing metadata, process timeout and OOM as incomplete/failure. A normal EOS still does not prove all source rows were extracted. |
| Server `/v1/chat/completions/input_tokens` | Formats the same chat request and uses `process_mtmd_prompt(..., true)` when a projector is loaded | Provides an implementation path to preflight actual multimodal token counts without generation; test counts against subsequent requests. |
| OpenAI-compatible chat completion | Usage plus `finish_reason`; EOS and stop-word termination both map to `stop`, limits to `length` | Loses some distinction present in native completion; do not infer EOS from `stop` alone. |

Sources: [tokenize implementation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/tokenize/tokenize.cpp#L144), [multimodal CLI generation loop](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/mtmd/mtmd-cli.cpp#L222), [server response serialization](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/server/server-task.cpp#L332), [multimodal count handler](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/server/server-context.cpp#L7235), [server API documentation](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/server/README.md).

For native text completion, `/tokenize` must receive the exact rendered prompt with `parse_special: true`; BOS handling must match the completion path. For image input, ordinary text tokenization is insufficient. Alternatively, the pinned [libmtmd interface](https://github.com/ggml-org/llama.cpp/blob/89a6a4704c2097f393ae644b0d8ede617e588639/tools/mtmd/mtmd.h) exposes image/text chunk token counts for a small native wrapper. Avoid implementing both transports without demonstrated need. Disable context shifting for the experiment and preflight prompt plus generation reserve against the configured context; preserve explicit failure rather than trimming source content.

## Scope of this verification

Read first-party model cards, Hub revision/tree/commit metadata, license texts, exact GGUF metadata and immutable engine source. Downloaded bounded ranges only: up to 8 MiB from each selected decoder and 64 KiB from each projector; no complete weights were downloaded or hashed in this research. Metadata ended at byte 5,934,560 for NuExtract and 5,934,289 for Qwen. The bounded ranges also contain a small initial portion of tensor storage; no tensors were loaded for inference.

Remaining runtime gates: complete-file verification, reproducible CPU image build, selected-template rendering tests, text smoke, two different fictional images with the same prompt proving image use, peak-memory/deadline measurements, token-limit and context-limit tests, child-process cleanup and the spike-owned no-egress audit. Keep measured failures and distinguish this admission recommendation from a completed Task 1.
