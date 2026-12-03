# Monorepo and current baseline architecture

The separately proposed [Azure architecture and implementation plan](docs/azure/proposal.html) and [management deck](docs/azure/presentation.html) describe a possible future cloud spike. They retain the JSON/evidence contract but require an approved cloud data boundary. No Azure resources or document-bearing calls are part of the implemented runtime described below.

The repository contains independent projects under [spikes/](spikes/README.md). The service architecture below describes `spikes/baseline`; the separate full-schema layout/semantic batch architecture is described at the end of this page. Its uniform command registration remains planned. Each spike owns its Python project/lock, source, tests and Dockerfile. The root runner/CI discover registered manifests; shared fixtures, historical benchmarks and documentation stay at repository scope. See [ownership and build conventions](docs/monorepo.md).

A PDF and JSON Schema enter one local service. Best-effort mode also accepts a single PNG/JPEG and an example JSON template. The service reads words and positions, proposes facts, checks the requested structure, and returns JSON with source evidence. No external AI service participates. See the [six-view architecture gallery](docs/diagrams/index.html) and [management presentation](docs/presentation/index.html).

```mermaid
flowchart TD
    A[Browser, API or CLI: document + requested shape] --> B[Input and schema checks]
    B --> C[Isolated CPU worker]
    C --> D{Raster content or unusable text?}
    D -->|No| E[Native PDF text and positions]
    D -->|Yes| F[Render PDF page or read image + local OCR]
    E --> G[Canonical pages, words and lines]
    F --> G
    G --> H[Match labels and table columns]
    H --> I[Normalize types and attach evidence]
    I --> J[Validate schema and review rules]
    J --> K[Accepted JSON or review candidate]
    G -. Optional local scalar proposals .-> L[GLiNER2]
    I --> M[Best-effort selection and projection]
    L --> M
    M --> N[Unapproved data + field metadata]
    L -. Strict suggestions remain unapproved .-> K
```

## Runtime

One FastAPI process accepts two concurrent jobs. Each starts a fresh Python child with a five-minute wall timeout. Linux workers also have CPU-time and output-file limits. Temporary uploads/results are removed after the request. No durable queue or database: a restart interrupts in-flight work; callers retry.

Compose supplies 4 GB RAM, 4 CPU cores, 128 processes, read-only filesystem, bounded temporary storage, zero core dumps and disabled container swap. Its bootstrap installs an IPv4/IPv6 OUTPUT firewall before Python imports, then switches to UID/GID 10001 and drops every capability with no-new-privileges. It permits API reply traffic and the exact internal healthcheck destination, blocking other outbound traffic including Docker DNS. The published port binds to `127.0.0.1` on a normal Docker bridge. This replaces the earlier lack of egress enforcement; it is not a multi-tenant sandbox or a guarantee about host/browser software. See the [privacy audit](docs/security/privacy-audit.md).

| Module | Responsibility |
|---|---|
| `schema.py` | Schema subset and admission bounds |
| `recognition.py` | Native PDF/OCR, canonical text and positions |
| `extraction.py` | Label/table matching, types, evidence and final validation |
| `pipeline.py` | Shared orchestration, hashes and timing |
| `worker.py` | Process lifecycle and temporary files |
| `api.py` / `cli.py` | HTTP/CLI input, optional bearer auth and output |
| `gliner.py` | Optional local model, token budget and span grounding; suggestions only |
| `privacy.py` / `__init__.py` | Local Host/Origin/auth boundary, CSP/no-store responses and pre-import telemetry controls |
| `deploy/entrypoint.sh` / `deploy/egress.nft` | Fail-closed container firewall initialization and permanent privilege drop |

One response envelope serves API and CLI: `status`, `payload`, `candidate`, `issues`, `evidence`, `pages`, `metadata`. `payload` is null unless all implemented acceptance checks pass. A review candidate is unapproved.

## Extraction boundaries

Labels come from property names, titles and `x-labels`. Scalars follow an explicit `:` or `#` separator on the same recognized line. Nested fields use qualified labels. Tables need all requested column headers and aligned cells. Repeated headers support multi-page tables; repeated values remain separate rows. Wrapped/complex tables are outside the reliable baseline.

When a schema requests an array, every page must have its complete table header. Otherwise a table-coverage issue blocks publication. This also sends cover pages to review; it prevents silently omitting headerless continuation rows.

Any raster image, even a logo, triggers full-page OCR. This conservative choice prevents native headers from hiding scanned tables, at the cost of more work and mandatory review. Word boxes are approximations within OCR regions. Evidence proves where recognized text came from, not whether OCR read the pixels correctly.

The baseline uses ISO dates, explicit booleans and bounded numeric parsing. It does not calculate totals, infer currencies, or interpret arbitrary semantic descriptions. GLiNER2 explores the semantic gap separately without weakening publication rules.

No durable queue, tenants, SSO, immutable review edits, audit database, packet segmentation, ERP posting, handwriting support or calibrated accuracy. See the [roadmap](docs/roadmap.md) and longer-term [enterprise design](docs/self-hosted-document-extraction-design.md).


## Evaluation architecture

`bench/cases/` records external source metadata, requested schemas, factual truth and page-level annotations; `bench/audits/` records independent review and adjudication. `bench/frozen.json` seals the 24 originals and baseline extractor hash. `bench/fetch.py` is explicit setup-only downloading with checksum enforcement. Public PDFs and full text remain in ignored `artifacts/`.

`bench/run.py` runs each case in an isolated worker, preserving failures and unique raw results. `bench/metrics.py` scores typed fields, complete ordered rows, acceptance and recognized-text span integrity. `bench/variants.py` creates separately grouped scan/blur/rotation/page variants. `bench/model.py` compares scalar GLiNER2 suggestions on a preregistered subset. None of these tools changes runtime acceptance policy. See [benchmark protocol](docs/benchmark-protocol.md) and [public benchmark](docs/public-benchmark.md).

## Best-effort response path

`best_effort.py` compiles example templates and projects grounded, scalar-schema-valid candidates into caller-shaped data. `fields` holds scores/evidence/alternatives by JSON Pointer; `containers` records missing or unverified structure. Label conflicts are collected through an opt-in extraction flag without changing strict defaults. Shared selected spans mark all participating fields ambiguous. Optional model inference preserves maximum overlapping-window scores; ties use physical source order. Scores remain uncalibrated.

The isolated worker accepts PDF or direct PNG/JPEG OCR in this mode. Images share OCR/canonicalization with scanned PDFs; there is no intermediate converted PDF. API model paths are server-configured. The optional Compose overlay supplies local weights and a 6 GB CPU container. Hard worker termination has no partial response. See [best-effort contract](docs/best-effort.md).

## Proposed next experiment

The [next-spike design](docs/superpowers/specs/2026-12-02-layout-semantic-spike-design.md) introduces a separate experimental structured-document representation, local semantic proposals and source-verified projection. It compares Docling and Paddle parser outputs using the same mapper against an image-only Qwen arm with a fixed post-generation evidence verifier. Separate locks/images keep candidate dependencies out of the current application during research. Only a measured, audited candidate would enter its own self-hosted image and experimental service, with a separate local port and the baseline preserved for comparison. The Docling/NuExtract full comparison is complete; the additional parser/model arms and independent service remain planned. The separate batch pipeline is described below; baseline behavior above is unchanged.

## Historical first layout/semantic increment

The [first-build report](docs/spike2-first-build.md) records the earlier one-page/string-field path, failed prompts and native-call audit. That limited diagnostic remains reproducible in `semantic.py` / `semantic_smoke.py`. The current full-schema path below supersedes it for comparison; the older smoke results are not a full-document benchmark.


## Layout/semantic batch architecture

The [new process diagram](docs/diagrams/07-layout-semantic.html) describes the implemented second path. A host CLI admits the PDF/schema and launches two sequential offline CPU containers. Docling reads native text or runs explicit English OCR, detects tables, and saves canonical pages, source cells, row/column geometry and PDF crop/rotation metadata. NuExtract maps that record to caller-defined scalar fields and fixed physical row keys. Text provenance uses each validated original character span rather than duplicating merged text across regions. Projection validates types and source quotes, restores ordered arrays, and withholds ambiguous or conflicting values.

The host owns the shared 600-second deadline and container cleanup. A hard timeout terminates the job without publishing partial model progress; its candidate is empty and the benchmark counts that failure. Each container has four CPUs, a selected memory ceiling (6 GiB for the comparison), no external network interface, read-only root/input/model mounts, UID 10001 and no capabilities. The model helper binds only unpublished loopback inside its container. The host passes the local parser record to the model as a read-only file; neither workload receives a Docker socket or host secrets.

`data` is the evidence-grounded review candidate. `proposal_data` retains normalized proposals with recognized row IDs before grounding; complete raw responses are recorded per call. Field metadata carries evidence, alternatives, status and null score/probability. Page/row coverage is explicit and `payload` stays null. A valid shape or matching quote cannot certify business-role accuracy, OCR correctness or table completeness.

This batch interface accepts the existing bounded JSON Schema subset, including nested objects, typed scalars and flat-object arrays. It does not yet accept example JSON templates or direct image input. It does not add an API, UI, durable queue, packet selector or confidence classifier. Root Compose still runs baseline. The [comparison protocol](docs/spike2-comparison.md) and [native-call audit](docs/security/spike2-full-runtime-audit.json) separate measured capabilities from remaining work.

The parser worker reserves a private result descriptor before loading providers, then routes process stdout to stderr through process exit. Python logging, native output and child processes cannot prepend diagnostics to the JSON result channel. This transport correction follows the frozen full comparison and is verified in a separate two-case retest; extraction rules and historical scores remain unchanged.

## Field-confidence batch architecture

The third independent project, [field-confidence](spikes/field-confidence/README.md), uses NuExtract3 directly on ordered page images. The [architecture diagram](docs/diagrams/08-field-confidence.html) shows the separation between extraction, independent source checks and experimental confidence. PDFium renders admitted pages; pdfplumber and local Tesseract retain native/OCR words and normalized coordinates. NuExtract3 receives groups of up to three images with a typed template derived from the caller's bounded schema. It preserves physical rows rather than deduplicating values. Truncated JSON is rejected, scalar conflicts remain unresolved and every page's processing outcome is recorded.

Source verification matches values to independent words and locations. Multiple physical matches, shared source conflicts and unsupported values are withheld from `data`, while typed proposals remain reviewable. This conservative matching can reject a correct visual extraction. It does not prove that a matching number is the right business field. Up to four uncertain **scalar** fields can receive a separate whole-page reread. Corrections are measured separately and disagreements stay withheld; array-index-only rereading failed the initial smoke and is excluded.

A local logistic classifier uses observable source/OCR/type/association features. A second sigmoid is fitted on separate calibration groups. Serialized artifacts contain numeric JSON parameters and bind to the exact model, source, immutable image, engine, OCR and system-package inventory. An artifact is unavailable outside its admitted configuration/domain. The experimental probability is distinct from the normal probability field, which remains null without real-domain validation. Completeness is a separate unknown and `payload` always remains null.

The host launches one fresh isolated container per document: no network, unpublished loopback inference, UID 10001, no capabilities, read-only root/inputs/models, four CPUs, 10 GiB RAM and a 600-second deadline. The GPU engine targets the observed RTX 5080; a separately compiled CPU engine exposes no GPU. Explicit setup may copy verified public weights into a new local Docker volume for efficient loading. Every job still verifies those bytes. No document enters setup or download paths. See the [privacy review](docs/security/spike3-privacy.md).

Benchmark A measures extraction/source checks, B filters the identical A candidates using experimental confidence, and C measures scalar rereading. B does not erase failed documents or change row order. Original public documents and correlated variants retain separate denominators. Forty-eight fictional documents provide preassigned train/calibration/test groups; they do not establish calibration on supplier data. Root Compose and the original demo still serve the baseline. This spike adds a CLI, not an HTTP service, UI, durable queue or enterprise workflow.

## Private cross-spike regression scoring

[Local shipment evaluation](bench/local/README.md) freezes private input PDFs, schema, owner reference and prior output outside Git. A committed descriptor pins its manifest. The standard-library `scripts/local_eval.py` verifies files and scores saved outputs independently of inference packages. It never invokes a model or fetches data. Future workers receive only their PDF and extraction schema; reference answers and prior predictions stay on the evaluation side. Scores and mismatch reports remain local.
