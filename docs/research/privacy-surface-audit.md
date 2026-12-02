# Application confidentiality surface audit

Audit date: 2026-12-02. Reviewed application snapshot: `c3be7efe1852a2cb9a39849564ac05da584a4233`, before any hardening from this audit. This is a read-only source audit plus synthetic probes; no application or regression-test changes were made by this reviewer.

## Conclusion

The reviewed application has no intentional document upload to a hosted inference service, analytics endpoint, external asset host, or schema-reference resolver. The UI sends documents to fixed relative API routes. Recognized content is inserted as text, never interpreted as HTML. API uploads cannot choose a server filesystem path. These are positive findings, not proof that every dependency or operating-system component cannot transmit data.

The application alone does **not enforce** the stronger promise that document data can never leave this PC. Network isolation is a separate deployment control. Browser/HTTP origin boundaries are incomplete; subprocesses inherit unrelated credentials; temporary storage and user-requested downloads have retention limits. Returning the complete recognized text to the caller is an intentional data transfer. A remote API client, a server hosted elsewhere, a network filesystem, or a synchronized download directory changes where that data goes.

There is no demonstrated cross-origin theft of previously processed documents in these probes. The service has no endpoint to retrieve another request's retained result. Findings below distinguish missing defenses from an observed exfiltration path.

## Findings and minimum changes

### P1: No Host or Origin gate for the default unauthenticated local service

Source: `src/docjson/api.py:20`, `:67`, `:69`, `:99`, `:115`.

With `DOCJSON_API_TOKEN` absent, the actual ASGI application accepted a multipart extraction request with `Host: attacker.invalid:8000` and another with `Origin: https://attacker.invalid`; both returned 200 and the synthetic result. The worker was replaced with a deterministic test stub for these boundary probes. Neither request caused a real external connection.

This leaves the application without its own DNS-rebinding Host defense and allows cross-site simple multipart submissions to start processing. Absence of CORS middleware does not reject those submissions. It does prevent ordinary cross-origin JavaScript from reading the response: the response has no `Access-Control-Allow-Origin`, and an Authorization preflight returned 405. Browser local-network restrictions, DNS-rebinding behavior and exploitability were not tested. A hostile page cannot select an arbitrary local file through this API; it would need possession of the bytes, user interaction, another browser flaw, or another compromise. No stored-document read API was found.

Minimum change: validate allowed Host values and reject untrusted `Origin` on state-changing requests before body parsing. Keep loopback binding and require a bearer token for any nonlocal deployment. Permit CLI/API requests without Origin under an explicit policy. Add tests for hostile Host/Origin, valid loopback Origin, absent Origin, IPv6 and configured authenticated clients.

The UI also has no `frame-ancestors`/`X-Frame-Options` policy. Framing is a possible route to deceptive user interaction, not a demonstrated document theft. Add `frame-ancestors 'none'` with the CSP described below.

### P2: Parsing workers inherit server credentials and network configuration

Source: `src/docjson/worker.py:15-28`.

`execute` copies **all** of `os.environ`. A real child launched through that function received synthetic `DOCJSON_API_TOKEN`, `HF_TOKEN` and `HTTPS_PROXY` values. Only booleans were printed; no real credentials were read into the report. Offline environment flags are then added, but they do not remove credentials or proxies.

No normal extractor path was found reading those credentials or sending them elsewhere. This unnecessarily increases the consequence of a native-parser/dependency compromise and supplies network credentials to code that does not need them. A network egress restriction limits one consequence but does not make inherited secrets necessary.

Minimum change: construct the worker environment from a small documented allowlist of required OS/runtime variables, local model/cache locations and offline flags. Exclude API/model-host tokens, cloud credentials and proxy variables. Test Windows process startup, Python imports and local model loading with that environment. Do not print the parent environment as an audit method.

### P3: Temporary storage is not a no-retention guarantee

Source: `api.py:145-173`, `worker.py:38-64`, `worker.py:67-88`; installed FastAPI multipart routing and Starlette `MultiPartParser`.

The normal API path writes the upload under a `docjson-upload-*` directory. `run_isolated` writes the schema and full JSON result under `docjson-job-*`. Successful synthetic requests removed their upload directories. The original upload filename `../../SYNTHETIC.pdf` was ignored; the fixed basename remained `document.pdf`.

An isolated synthetic subprocess calling the real `run_isolated` exited abruptly after schema creation, bypassing context cleanup. Its `schema.json` remained in a dedicated directory under `artifacts/privacy-crash-temp/`. No existing process was killed. This reproduces the ordinary crash limit of `TemporaryDirectory`; the module docstring's unconditional “No documents or result artifacts survive the request” is too strong. If a parent is killed while a real worker is active, it also cannot reliably reap that worker or remove the result it later writes.

FastAPI parses multipart form data **before** resolving the route's `authorize` dependency. The installed Starlette parser uses `SpooledTemporaryFile` with a 1 MiB spool threshold, so sufficiently large uploads can reach temporary storage even when auth subsequently rejects the request. BodyLimit bounds total body size but does not change that ordering. No arbitrary server path or remote file source is exposed by this flow.

Minimum change: describe normal cleanup accurately; use deployment-owned restricted temporary storage, preferably the container's bounded tmpfs, and define startup/crash cleanup without deleting unrelated user files. Authenticate at an outer HTTP layer before multipart parsing. OS swap/pagefiles, dumps, backup agents, indexing, antivirus and endpoint tools need separate operational policy; filesystem unlinking is not secure erasure.

### P4: Browser response policy does not restrict retention or future outbound script activity

Source: `api.py:83-84`, JSON responses from both extraction routes, `static/index.html`.

UI and synthetic extraction responses had no `Cache-Control`, CSP, `Referrer-Policy`, or framing policy. The UI contained no external asset references, no unsafe document-to-HTML sink and no intentional outbound telemetry. No unexpected browser caching or script execution was observed, because no browser was controlled. Missing headers are a defense gap, not proof that browsers cache POST results or that an XSS exists.

Minimum change: add `Cache-Control: no-store` to sensitive responses and the UI, plus `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, and a CSP allowing only required same-origin connections and the current inline script/style through hashes or nonces. Include `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`, `form-action 'self'`, and explicit resource directives. Avoid enabling broad remote hosts merely to simplify policy. CSP is defense in depth; it is not a replacement for host/browser egress isolation and cannot govern privileged extensions.

### P5: Full results, explicit downloads and CLI paths are intentionally data-bearing

Source: `pipeline.py:16-36`, `best_effort.py:233-254`, `cli.py:11-85`, `static/index.html:96-98`.

Every full result includes complete recognized page text, source excerpts, inferred values, schema-derived field names and a document SHA-256. Schema-validation messages can contain rejected values; `containers.item_schema` can reproduce supplied schema annotations. These responses and downloaded files must be treated as documents, not harmless diagnostics. Hashes can identify known documents.

The CLI writes to caller-selected paths (and prints the entire strict result to stdout when `--out` is omitted). `suggest` processes prior result files in the CLI process and writes suggestions. Output directories can be cloud-synchronized or network-mounted; on Windows a caller-selected UNC path can cause SMB filesystem access. No locality or unsynchronized-directory check exists. These are explicit user-directed I/O paths, not a hidden application upload. Error stderr can include local filenames and schema/property content. Terminal logging is outside the app's control.

UI downloads use local Blob URLs and fixed filenames; there is no upload in the download function. Browsers may persist them in a synchronized default download folder. The token is held in a password input only; the app has no cookies, localStorage, sessionStorage, IndexedDB, service worker or clipboard API. Files, inputs and results remain in page memory until replaced or the page closes. Browser session restore, autofill behavior, extensions and browser/OS crash reporting were not tested.

Minimum change: document full-result sensitivity and local unsynchronized output requirements. Keep explicit user downloads. If the product needs minimized responses, add a separately specified option to omit full pages rather than silently changing evidence semantics.

## Function-by-function coverage

Every function below was read in full. “No network/file write” describes that application function's own operations; calls into libraries are identified separately and do not imply every transitive implementation line was audited.

| File / function or feature | Confidentiality-relevant behavior and conclusion |
| --- | --- |
| `api.BodyTooLarge` | Marker exception only. |
| `api.BodyLimit.__init__` | Stores downstream ASGI app. |
| `api.BodyLimit.__call__`, nested `limited_receive` | Checks declared and observed body bytes; emits fixed errors; no document logging or outbound call; no auth/Host/Origin enforcement. |
| `api.authorize` | Constant-time bearer comparison when configured; no cookie authentication; defaults to disabled. The value is not returned. Runs after form parsing. |
| `api.health` | Static status/version/device response; no document state. |
| `api.index` | Fixed packaged HTML via FileResponse; no caller path. Missing response security policies noted above. |
| `api.example` | Name and variant allowlists; fixed paths under server-configured EXAMPLES. No upload/result retrieval or caller traversal. An administrator changing EXAMPLES/symlinks changes the trust boundary. |
| `api.extract` | Parses bounded JSON, compiles before processing, returns schema error text to caller; closes invalid upload. No URL resolver. |
| `api.best_effort` | Bounded schema/template parsing; model directory comes from server environment, never a submitted path. Error reports are to requester. |
| `api.uploaded_result` | Two processing slots, bounded temporary upload, fixed filename, threadpool worker invocation, normal cleanup, fixed worker failure messages. Multipart parsing precedes slot acquisition. |
| FastAPI generated routes | Docs/Redoc disabled; default `/openapi.json` remains and exposes API shape, not document values. No extra document store endpoint found. |
| `worker.WorkerError` | Error type only. |
| `worker.execute` | Launches argument vector without shell; suppresses stdout/stderr including parser diagnostics; timeout kills/reaps direct child; inherits environment. No OS sandbox or network filter in this function. |
| `worker.run_isolated` | Serializes schema to owned temp path, passes paths as subprocess arguments, reads full result, removes temp folder on normal exit/exceptions. API input cannot supply model path. |
| `worker.main` | Linux CPU/output-file limits; reads local schema, runs pipeline, writes JSON; DocumentError/SchemaError returned as strings. Paths on argv reveal location but not document text. Internal module invocation is not a remote endpoint. |
| `cli.main`: serve | Defaults to 127.0.0.1, disables Uvicorn access log; caller can explicitly bind another address. No TLS/network exposure policy supplied. |
| `cli.main`: extract | Explicit input/output filesystem paths, strict result to stdout or file, optional approved payload file. No automatic upload. |
| `cli.main`: best-effort | Explicit local document/contract/model paths, full result saved. Child isolation shared with API. |
| `cli.main`: suggest | Loads saved pages and local model in CLI process; no worker stdout suppression around model loading. Explicit output file. Library logging is a separate audit scope. |
| `cli.main`: errors | Caught failures printed to stderr; may contain user data or paths. No log collector configured by app. |
| `schema.SchemaError`, `schema.kind` | Supported-type validation and error class only. |
| `schema.pointer` | Escapes `~` and `/` in JSON Pointers; does not interpret as file or URL. |
| `schema.compile_schema`, nested `visit` | Bounds depth/leaves/size and permits only explicit keywords. Rejects `$ref`, `$dynamicRef`, `$id`, other reference/assertion mechanisms before jsonschema checking. Only exact standard Draft 2020-12 `$schema` permitted. Annotation strings/objects are inert data. Deepcopy retains supplied annotations in memory. |
| `pipeline.run_pipeline` | Local recognition/extraction; returns full text and hashes. File read for SHA-256, no write/network/logging. |
| `best_effort.request_schema`, nested `infer` | In-memory shape/type conversion; example scalar values discarded as answers. No file/network/logging. |
| `best_effort.confidence` | Constructs score metadata only. |
| `best_effort.grounded` | Checks page-local string slice, no external reference resolution. |
| `best_effort.assemble`, nested `scalar`, `visit` | In-memory candidates, evidence and validation; includes text/values in outputs. Validators receive compiled supported schemas. No persistence/network. |
| `best_effort.run_best_effort` | Reads file signature/hash, invokes local pipeline/model, exposes only model exception class name. Does not invoke setup/download scripts. |
| `extraction.labels`, `label_pattern` | Schema-derived labels; uses `re.escape` for dynamic label regex pieces. No interpretation as URLs or code. |
| `extraction.normalize` | Numeric/date/boolean parsing; no file/network calls. Some date parser error strings may quote input and become issues. |
| `extraction.evidence` | Copies source slices, coordinates and OCR scores into response. |
| `extraction.extract`, nested `issue`, `assign`, `scalar`, `table`, `build` | In-memory matching/normalization; response carries values/evidence/validation messages; no log, file write or network call. |

## UI feature coverage

| Function / handler | Reviewed behavior |
| --- | --- |
| HTML/CSS resources | Entire stylesheet and script are inline; system font stack; no external scripts/images/fonts/frames/imports. |
| `byId`, `headers` | Fixed DOM lookup and optional bearer header; token is not in URL or browser storage. |
| `status`, `resetResult` | Text-only updates; clears stale results/download state on changed input; does not clear token/input file. |
| `checkedFetch` | The only app fetch wrapper; caller sites supply fixed relative API paths. Uses ordinary fetch redirect behavior, no explicit same-origin assertion or `redirect: 'error'`. Server defines no external redirect destination on normal routes. |
| Load-example handler | Two local relative fetches; names/variants selected from fixed options and revalidated by server. Blob becomes File in memory. Version guard rejects stale loads. |
| PDF-change/schema-input handlers | Update local state using textContent; filename not interpreted as HTML. No upload until Extract. |
| Schema-file handler | Reads user-selected File locally with `.text()`; no upload until Extract; version guard. |
| Mode/contract/model handlers | Change UI state and reset results; no network. |
| Run handler | JSON syntax check; FormData sends selected file and schema/template only to strict/best-effort relative endpoint. Renders payload, errors, fields, evidence and pages via textContent and safe element creation. No document string is used as href/src/style/HTML. |
| `download` and three download handlers | Serialize selected data to Blob, create temporary `blob:` link with fixed name, revoke URL after one second. User-requested local persistence; no server callback. |

The management presentation and diagram gallery were also checked for resource-loading constructs. The presentation embeds its fonts as data URLs; its save handler creates a local HTML Blob download and navigation changes a URL fragment. Its license text contains web addresses, which are not font requests. These presentation files are not part of the upload/result service UI. A browser appearance/printing check remains unverified.

## Reproducible evidence

- Synthetic probes: `.venv/Scripts/python.exe artifacts/privacy-surface-audit.py`; script and output `artifacts/privacy-surface-evidence.json` are local ignored audit artifacts. They use in-process TestClient, a fake extraction result, socket denial for schema checks, synthetic environment values and a dedicated synthetic crash directory. No real sensitive document or credential is used. The crash probe deliberately preserves its synthetic evidence.
- The probe measured: hostile Host 200; foreign Origin 200; CORS preflight 405 without allow headers; missing token 401/configured token 200; three upload temp paths removed; traversal-like filenames ignored; references rejected; inert annotation reference accepted without socket use; three synthetic environment values inherited; abrupt parent exit leaves schema.
- Existing application tests: `.venv/Scripts/python.exe -m pytest tests/test_api.py -q`: **10 passed**, including real isolated native extraction and best-effort handling, invalid inputs, token checks and worker timeout/stderr behavior.
- Existing UI handler tests: `node --test scripts/test_ui.mjs`: **5 passed**. These execute page handlers in Node with DOM/fetch stubs; they are not browser automation or browser security verification.
- Read installed FastAPI routing order and Starlette spool creation to verify pre-auth multipart parsing. This was a focused dependency source check, not an audit of those entire packages.

## Explicit exclusions

This report does not certify all third-party source/native binaries, PDF/ONNX/PyTorch exploit resistance, supply-chain provenance, dependency vulnerabilities, every malformed input, OS/browser telemetry, extensions, disk encryption, ACLs, swap/dumps, synchronized folders, outbound packet capture, actual DNS rebinding/CSRF/clickjacking exploitation, or browser persistence. It does not audit Docker/host firewall enforcement; that belongs to the deployment review. It does not assert offline flags prevent arbitrary socket use. No browser or desktop app was controlled. No actual confidential document was processed. Setup/build/model-download tools and benchmark download tools are separate from the audited request path.
