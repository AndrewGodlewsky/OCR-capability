# Runtime dependency privacy audit

Audit date: December 2, 2026. Scope: the installed Windows virtual environment, the application recognition/model call paths, and selected upstream documentation. This records the code inspected before the concurrent privacy-hardening changes; recommendations below are not claims that those changes have been implemented or verified.

The application selects local OCR and local GLiNER2 inference. I found no cloud inference fallback in those selected Python paths. However, the installed ONNX Runtime ships with a default-on telemetry policy, and document-derived values can enter dependency diagnostic logs. Offline model flags alone cannot establish that nothing leaves the computer. Enforce outbound isolation, disable telemetry before dependency initialization, and keep parser diagnostics out of durable logs and responses.

## Findings requiring action

| Finding | Evidence | Required control |
|---|---|---|
| ONNX Runtime telemetry is not disabled by the original application | Installed `onnxruntime/Privacy.md`; RapidOCR `utils/infer_engine.py:30` creates sessions without calling a telemetry disable API | Set `ORT_DISABLE_TELEMETRY=1` before importing ONNX Runtime, and call `onnxruntime.disable_telemetry_events()` before OCR sessions for the legacy Windows provider. Also block outbound network traffic below Python. |
| Document content can enter dependency diagnostics | `pdfminer/pdfinterp.py:1038` logs a malformed PDF operand; `gliner2/processor.py:1633` logs the offending text token; `gliner2/inference/runtime.py:507` logs exceptions | Suppress or replace dependency diagnostics in document workers; never reflect captured stderr in HTTP errors. Use synthetic markers to test both successful and failed parsing. |
| HF flags are cached at import time | `huggingface_hub/constants.py:162`; `transformers/utils/hub.py:81`; GLiNER tokenizer loading omits `local_files_only` | Establish offline/telemetry environment at process startup, before any third-party import. Retain `local_files_only=True`, verified local directories, and network enforcement. |
| GLiNER's encoder loader permits model-supplied Python | `gliner2/models/base.py:616` passes `trust_remote_code=True`; Transformers `models/auto/auto_factory.py:425` dispatches `auto_map` | Treat model directories as trusted code. Reject dynamic-code configuration, pin expected model identities/configuration independently of an editable adjacent manifest, and mount weights read-only. |
| Image format rejection happens after parser selection | Original `recognition.recognize_image` uses `Image.open(path)` before checking PNG/JPEG | Pass `formats=("PNG", "JPEG")` to `Image.open`, retaining existing size and frame checks. This narrows parsing exposure; it is not an observed exfiltration exploit. |

### ONNX Runtime: distinguish policy, binary evidence, and observed traffic

The **installed** `onnxruntime/Privacy.md` says official builds enable telemetry and describes two implementations: Windows TraceLogging/ETW and a cross-platform 1DS uploader. It says the pre-initialization environment switch prevents the 1DS uploader, events, and persistent device identifier from being created. It also says API suppression alone can occur after a minimal initialization event, and the environment switch does not control the legacy Windows ETW backend. Both controls are therefore necessary for a portable deployment.

The installed Windows `onnxruntime.dll` and `onnxruntime_pybind11_state.pyd` contain printable `WindowsTelemetry`, `EnableTelemetryEvents`, and `DisableTelemetryEvents` strings. The same scan did not find `ORT_DISABLE_TELEMETRY` or a 1DS ingestion endpoint. This suggests the inspected Windows wheel includes the legacy provider; a strings scan does not prove its complete build configuration. The shipped policy describes more platforms than this one wheel. No packet capture or native syscall trace was performed in this dependency sub-audit, and no actual upload of document content was observed.

Do not infer that telemetry sends document images or recognized text: that was not established. Conversely, the requirement that *nothing* leaves the computer includes operational telemetry. Native networking can bypass Python socket monkeypatches. Kernel-level egress enforcement must cover every document-handling process and its children. An offline smoke test proves an exercised path can finish without internet; it does not prove that every path declines to attempt a connection.

The [official ONNX Runtime C API documentation](https://onnxruntime.ai/docs/api/c/struct_ort_api.html) documents `DisableTelemetryEvents`. The [official C deployment guide](https://onnxruntime.ai/docs/get-started/with-c.html) describes Windows telemetry controls. The installed `Privacy.md` is the principal version-specific evidence here; it is more complete than older ETW-only summaries.

### Diagnostic content is a confirmed reachable behavior

A read-only, synthetic probe called `PDFPageInterpreter.do_MP(None, b'PRIVACY_SYNTHETIC_TOKEN')` with a temporary in-memory logging handler. The captured warning was:

```text
Cannot define marked-content point because b'PRIVACY_SYNTHETIC_TOKEN' is not a PSLiteral
```

This proves a parser warning can contain input bytes even without DEBUG logging. In normal parsing, `PDFPageInterpreter.execute` dispatches PDF operators to these methods. Other examples include malformed text matrices (`pdfinterp.py:1247`), parser tokens/stacks (`psparser.py:634`), PDF objects at DEBUG (`pdfdocument.py:867`), and metadata keys/exceptions (`pdfplumber/pdf.py:67`).

GLiNER's empty-subword warning includes a source token. Its exception handler emits a traceback and exception message. These are diagnostic risks even though the inference functions contain no direct upload call. Whether they persist or leave the host depends on the worker's stderr handling, logging handlers, container log driver, and external log collection. Those deployment/application paths belong to the broader audit.

### Offline configuration and model trust

`LocalGLiNER.__init__` verifies the local bundle, sets HF offline/telemetry environment variables, then imports Torch and GLiNER2. That order is appropriate in a fresh worker. A synthetic process imported `huggingface_hub.constants` first with offline variables absent, then set `HF_HUB_OFFLINE=1`; the cached constant remained `False`. Embedded callers that import the library earlier therefore need startup-level policy.

GLiNER's `load_extractor_tokenizer` calls `AutoTokenizer.from_pretrained(repo_or_dir)` without forwarding the loader's `local_files_only` flag. For the inspected valid local directory, Transformers resolves files locally, and fresh-worker offline constants add another barrier. This is an import-order weakness, not evidence that the pinned tokenizer uploaded document text.

The encoder config at `models/gliner2-base-v1/encoder_config/config.json` identifies `deberta-v2` and has no `auto_map`. Thus the inspected bundle selects Transformers' installed model implementation. GLiNER nevertheless passes `trust_remote_code=True` to `AutoModel.from_config`; a different config can select Python from a local or cached dynamic module. Offline mode does not make cached executable code harmless. The adjacent model manifest checks listed file hashes but is itself editable and does not establish authenticity or reject extra files. Its checks are useful against accidental corruption, not a malicious replacement of both files and manifest.

PyTorch also loads installed `torch.backends` entry points at import by default (`torch/__init__.py:3524`). Metadata inspection found **zero** such entry points in this environment. `TORCH_DEVICE_BACKEND_AUTOLOAD=0` reduces future extension exposure. `TORCH_LOGS_OUT` can install file handlers, and `TORCH_TRACE` / `TORCH_COMPILE_DEBUG` can activate trace destinations (`torch/_logging/_internal.py:1180`). Keep diagnostic environment variables out of document workers unless deliberately reviewed.

## Inspected call paths and coverage

Paths below are relative to `.venv/Lib/site-packages`, except explicitly identified application files. The review followed IO, configuration, logging, and dispatch boundaries and screened supporting numerical code. It did **not** exhaustively prove every instruction in every transitive Python module or native binary.

| Component | Invoked path inspected | Local state and networking assessment |
|---|---|---|
| Application model adapter | `src/docjson/gliner.py`: `verify_bundle`, `LocalGLiNER.__init__`, `predict`, `suggest` | Reads and hashes local bundle files, supplies strings to inference, returns grounded spans. No selected hosted API. Error strings can contain dependency exception details. |
| GLiNER public facade | `gliner2/__init__.py` lazy exports; `inference/engine.py` classes; `inference/runtime.py` `from_api`, `create_schema`, `extract_entities`, `extract`, `batch_extract`, `_extract_from_batch` | Local `GLiNER2` is a span model, not an automatic local/cloud router. `from_api` is a separate explicit method. |
| GLiNER local loading | `models/span/model.py:795` `from_pretrained`; `models/loading.py` `checkpoint_file`, `load_checkpoint_state_dict`, `apply_post_load_options`; `models/base.py` tokenizer/encoder helpers | Existing local directory resolves config and weights by filesystem path. Safetensors is preferred; a missing file permits a `torch.load(..., weights_only=True)` fallback, but the application requires `model.safetensors` in its verified bundle. CPU standard attention and no compilation are selected. |
| GLiNER preprocessing/inference | `processor.py` `SchemaTransformer`, `transform_record`, `_transform_record`, inference collation and token encoding; `training/trainer.py` `ExtractorCollator`; inference span decoder/overlap and word splitter | Source text, schemas, tensors and a per-instance 50,000-token LRU reside in memory. The trainer module is imported for its collator, but no trainer instance, W&B initialization, training dataset persistence or checkpoint save is selected. URL-like strings in the word splitter are token patterns, not fetches. |
| HF Hub / Transformers | `huggingface_hub/constants.py`, `utils/_http.py`, `utils/_telemetry.py`; Transformers `configuration_utils.py`, `tokenization_utils_base.py`, `utils/hub.py`, `models/auto/auto_factory.py` | Offline constants suppress HF telemetry and install an HTTP adapter that raises. Local directory resolver returns local files. General download helpers, URL support, cache writers and dynamic-module loading exist; ordinary pinned local inference does not require them. |
| Torch / tokenizers / safetensors | Torch import/extension/logging setup; GLiNER CPU tensor dispatch; `safetensors/torch.py` `load_file` to native `safe_open`; tokenizer loading to native fast tokenizer | Weights are read locally and tensors remain in process for the selected path. Hub downloading, distributed communication, model saves and profiler exports are separate APIs not selected here. Native internals were not exhaustively audited. |
| Application PDF recognition | `src/docjson/recognition.py` `recognize`, `ocr_words`, grouping/canonicalization | Reads a bounded local file. Native words or rendered pixels go into local in-memory processing. No PDF URL navigation or attachment extraction is requested. |
| pdfplumber / pdfminer | `pdfplumber/pdf.py` `PDF.open`, constructor, pages, close; `page.py` layout, object parsing, word extraction; pdfminer document/parser/interpreter/CMap loading | Reads local input, interprets PDF content operators, retains page/font/object caches in memory. CMaps are local gzip JSON; installed `CMapDB._load_data` constrains resolved paths and does not use the older pickle CMap loader. `CMAP_PATH` can redirect a trusted font-map search directory. PDF links/actions are parsed data, not browser navigation. Diagnostic content remains a risk. |
| PDFium wrapper | `pypdfium2/_library_scope.py` initialization; `_helpers/document.py` constructor, `_open_pdf`, page access/close; `_helpers/page.py` rendering; bitmap-to-Pillow transfer | `FPDF_LoadDocument` opens a local path; `FPDF_RenderPageBitmap` renders to allocated memory. Application does not initialize forms or supply JavaScript/network callbacks. Installed PDFium version metadata is `159.0.8149.0`, flags `[]`. Native parser/rendering vulnerabilities are outside proof by Python inspection. |
| Pillow | `Image.open`, PNG/JPEG plugin open/load boundaries, `ImageOps.exif_transpose`, conversion/paste; PDFium bitmap conversion | Normal selected paths read images and manipulate pixels in memory. Pillow also has save/show helpers and JPEG `load_djpeg` using a subprocess/tempfile; these are not called here. Original unrestricted `Image.open` nevertheless selected other format parsers before application rejection. |
| RapidOCR | `main.py` constructor/call/result path; `utils/load_image.py`, configuration/model path resolution; detector/classifier/recognizer and `utils/infer_engine.py` | Application passes NumPy arrays, not paths/URLs, to OCR. Model paths point to ONNX files bundled in the wheel; missing files raise. CPU provider selected. CLI visualization/logging saves are outside the library path. YAML is parsed with `yaml.Loader`, but the selected YAML is the installed package's configuration, not uploaded user input; package configuration must remain trusted. |
| ONNX Runtime | `__init__.py`, `capi/onnxruntime_inference_collection.py` session creation/run and profiling boundary; installed privacy policy and native string scan | Native inference receives image tensors. RapidOCR does not set profiling or an optimized-model output path. The wrapper's CPU fallback stays local, but native telemetry is an independent outbound/state concern. |
| Supporting libraries | NumPy, OpenCV, Shapely, pyclipper, PyYAML, cryptography/CFFI, HTTP libraries and utilities inventoried; dataflow into image geometry, tensor and local font/decoder operations screened | These packages were not all audited line by line. HTTP libraries being installed does not by itself mean documents are uploaded; their reachability matters. Numeric/image/native libraries still enlarge the trusted execution base. |

### Cloud-capable APIs present but not selected

`gliner2/api_client.py` has a real hosted client: `GLiNER2API.__init__` reads `FASTINO_API_KEY`, defaults to `https://api.fastino.ai`, and `_make_request` sends both `text` and `schema` via `requests.Session.post` to `/gliner-2`. Importing the facade defines that class; it does not instantiate it or send a request. The application calls `GLiNER2.from_pretrained`, not `GLiNER2.from_api`, `API`, or `GLiNER2API`. No fallback to these methods was found in the selected local inference path.

HF telemetry uses a background queue and a HEAD request to `/api/telemetry/...` when explicitly invoked and not disabled. HF model downloads and Torch Hub downloads exist in the installed packages. GLiNER trainer W&B and model-upload/save functions also exist. These capabilities are reasons to enforce runtime boundaries, but reporting them as observed document uploads would be inaccurate.

## Installed versions

Collected with `.venv/Scripts/python.exe` and `importlib.metadata.version`; no package installation, synchronization, model download or model inference was performed for this sub-audit. These are the Windows environment's versions, not a claim that a separately built Linux image has identical native artifacts.

| Packages | Installed versions |
|---|---|
| Model stack | gliner2 2.2.0; transformers 4.57.6; huggingface-hub 0.36.2; torch 2.15.0+cpu; tokenizers 0.22.2; safetensors 0.8.0 |
| Additional installed model dependencies | peft 0.22.0; accelerate 1.16.0; sentencepiece not installed |
| OCR stack | rapidocr-onnxruntime 1.4.4; onnxruntime 1.32.0; opencv-python 5.1.0.95; numpy 2.5.5 |
| Documents/images | pdfplumber 0.11.11; pdfminer-six 20260107; pypdfium2 5.15.2; Pillow 13.0.0 |
| Geometry/configuration | shapely 2.2.0; pyclipper 1.4.0; PyYAML 6.0.4 |
| Crypto/encoding | cryptography 51.0.0; cffi 2.1.1; charset-normalizer 3.5.3 |
| HTTP | requests 2.34.2; urllib3 2.8.0; httpx 0.29.0; certifi 2026.11.20 |
| Utilities | filelock 4.3.2; fsspec 2026.9.0; tqdm 4.70.1; regex 2026.11.30; packaging 26.4 |

The model bundle declares `fastino/gliner2-base-v1` revision `f9634218e53580c56edf0de97ca1a7d3f1c2354e`. The existing bundle-manifest hash-validation implementation was inspected; this sub-audit did not independently rehash the 845 MB bundle.

## Verification limits and follow-up evidence

Completed: installed-version inventory; local/cloud dispatch inspection; offline constant timing reproduction; synthetic parser-warning reproduction; Windows ONNX native string inspection; selected local model-config inspection. No sensitive documents, real credentials, browser automation or cloud inference requests were used. Public web research used package names and telemetry questions only.

Required integration verification: run synthetic native PDF, scanned PDF, PNG/JPEG, malformed-input, and optional model paths with outbound isolation already active; verify cold import and error paths; inspect filesystem changes and logs for synthetic markers; test direct networking attempts from native code as well as Python. Compare the actual deployed image's package versions and telemetry controls. Recheck after dependency upgrades.

Native libraries, OS services, antivirus, crash reporting, pagefiles/swap, backups, synchronization tools, browser extensions and the Docker host remain outside this dependency inspection. In-memory processing does not promise secure erasure or absence from OS crash/swap storage. This is a focused privacy audit with concrete findings, not a claim that every vulnerability or every possible egress path has been eliminated.

## Subsequent mitigation review

The earlier findings remain a record of the pre-fix implementation. A later read-only review on the same date inspected the proposed `docjson` startup policy, `create_ocr`, image allowlist, model trust policy, worker environment and CLI suggestion changes. No new material defect was found in those inspected changes.

`docjson.__init__` now sets privacy variables before its dependency imports. `create_ocr` also disables ONNX Runtime telemetry through the API before constructing RapidOCR sessions. Image opening now restricts parser dispatch to PNG/JPEG. The independent application `trusted-model.json`, exact manifest comparison and file hashes constrain the loader to the inspected configuration, including its lack of dynamic-code mappings. Setup verifies downloaded bytes against that policy instead of rewriting it. The worker passes an explicit environment allowlist, disables user site packages, discards stdout/stderr and disables Linux core dumps. CLI suggestions now use that worker.

Targeted verification of these changes: `tests/test_privacy.py` and `tests/test_gliner.py` with `-m "not model"` produced **10 passed, 1 deselected**. This review did not execute model inference or verify the deployed Linux image. The inventory above remains a Windows inventory; Linux wheels and native telemetry providers must be checked in the actual image.

These application controls cannot undo telemetry emitted before an embedding application imports `docjson`. Direct native Windows use still needs host egress controls for the same network guarantee as an enforced container. Model files must also remain immutable between verification and loading; read-only container mounts prevent the container from changing them but do not prevent a privileged host process from doing so. Kernel network-policy and deployment verification belong to the broader audit.
