# Self-hosted PDF to JSON service design

> Historical enterprise proposal. A narrower working spike now exists: see [current architecture](../architecture.md), [decisions](../decisions.md), and [measured evaluation](evaluation.md). Features described here are not automatically implemented.

Prepared December 2, 2026. Proposed design for invoices, shipping documents, and packing lists. Companion: [implementation backlog](superpowers/plans/2026-12-02-document-extraction.md).

Build a Python service that accepts a PDF and a supported JSON Schema, extracts facts locally, and returns a schema-valid payload with separately retrievable evidence. Start with native PDF text, Docling for layout and tables, RapidOCR for scanned content, and GLiNER2 for schema-conditioned field candidates. Keep normalization, row association, acceptance decisions, and JSON construction in application code.

**GLiNER2 is a plausible component, not a complete PDF extraction product.** Its repository and the base/large v1 model cards declare Apache-2.0. This supports a commercial self-hosted direction, subject to the license conditions and a dependency/artifact review. Its suitability for these document families remains an evaluation question. See the [GLiNER2 source and licensing assessment](research/gliner2-assessment.md).

The delivery has two forms: a single-container appliance for local use and small installations, and a Docker Compose deployment separating API, workers, and PostgreSQL for production. Both process documents entirely on the customer's infrastructure. A single machine or container does not provide high availability.

## 1. Requirements and explicit assumptions

The user requires PDF plus caller-supplied JSON Schema to populated JSON; invoice, shipping, and packing-list support; self-hosting in Docker; and a CPU baseline with optional GPU acceleration. The supplied HTML favors extractive models, source evidence, deterministic validation, and reusable API contracts. Its Azure services and pricing assumptions are superseded by the self-hosting requirement.

Proposed starting scope, rather than additional user requirements:

| Decision | Initial behavior |
|---|---|
| Documents | Digital, scanned, and mixed PDFs; one logical business document per request, potentially many pages |
| Language | English printed documents first; other languages enter only after OCR and extractor evaluation |
| Data | Explicit fields, nested address/party objects, and one level of repeated line-item objects |
| Accuracy policy | Abstain on missing, ambiguous, unreadable, or unsupported content; never invent a required value |
| Transformations | Whitelisted date/number normalization; calculation and unit conversion disabled by default |
| Generative AI | Disabled by default; any later fallback is local and policy controlled |
| Delivery | Async API plus a CLI using the same pipeline; EDI adapter after the core API is proven |
| Pilot limits | 25 MiB/file, 50 pages, 128 KiB/schema, 100 leaf fields, nesting depth 5, 1,000 rows/array |
| Exclusions | Handwriting guarantees, signature verification, cross-document reconciliation, arbitrary schema logic, automatic ERP posting |

Limits are configurable service admission controls. Exceeding one produces an explicit error or review state, never silent truncation. Schema depth counts the root as 1; an array's item schema adds one level. The caller can request unfamiliar fields using descriptions, but successful schema compilation is not a guarantee that the model can extract them.

A concatenated packet containing multiple unrelated invoices is rejected or sent for review in v1. Later document segmentation must preserve boundaries and emit one result per logical document under a separately versioned batch contract.

## 2. Approaches and recommendation

| Approach | Advantages | Tradeoff | Decision |
|---|---|---|---|
| Local OCR/layout + GLiNER2 + deterministic assembly | CPU path, direct evidence, flexible field descriptions, optional inference cost | Requires row grouping, schema adapter, calibration, and exception handling | Recommended first implementation |
| Local OCR/layout + field/candidate cross-encoder | Directly tests the classifier idea in the notes; explicit hard negatives | Pair count grows with fields and candidates; useful task-specific labels likely needed | Challenger if GLiNER2 misses critical fields |
| Local vision-language model for every document | Flexible interpretation and complex visual reasoning | Larger memory/compute footprint; plausible but incorrect values; evidence still needs verification | Optional GPU benchmark and selective fallback |

Do not train a custom model before establishing the first baseline and its error categories. Do not add a vector database, agent framework, or cloud service to the primary path.

## 3. Data flow and trust boundaries

```text
Caller supplies PDF + JSON Schema + extraction policy
                     |
         Auth, limits, schema compilation
                     |
        Durable document + job acceptance
                     |
        Isolated PDF inspection and parsing
                     |
      +--------------+----------------+
      |                               |
 Usable native text              Scans / broken text
 pdfplumber                     Local RapidOCR
      +--------------+----------------+
                     |
         Docling layout and table structure
                     |
 Canonical pages, text spans, coordinates, tables, rows
                     |
   Field candidates + GLiNER2 + table row association
                     |
      Evidence, types, completeness, business rules
                     |
       +-------------+----------------+
       |                              |
 Accepted payload              Missing / conflicting /
 + evidence                    incomplete -> review
```

The public API is the authentication boundary. Parser subprocesses receive only the current document and bounded scratch space; they get no database credentials or network access. Workers access internal storage and the job database. The inference path has no public internet access. A Docker container alone is not the complete isolation strategy: use non-root execution, restricted mounts, process/resource limits, and a hardened runtime where the threat model calls for it.

## 4. Selected components and alternatives

| Responsibility | Starting choice | Reason and boundary |
|---|---|---|
| API and request types | FastAPI, Pydantic | Typed service contract; Pydantic does not replace validation against the caller's schema |
| Consumer schema validation | Python `jsonschema`, Draft 2020-12 | Explicit validation independent of model output |
| Native text | pdfplumber | Characters, coordinates, lines, and basic tables from digital PDFs |
| Rendering | pypdfium2/PDFium | Local rendering; isolate calls in processes |
| Layout and table structure | Docling standard PDF pipeline | Preserve table structure and page provenance; do not enable VLM enrichment by default |
| OCR | RapidOCR with ONNX Runtime CPU | Local OCR, explicit English model selection and frozen artifacts |
| Extraction | GLiNER2 adapter, base checkpoint first | Runtime field descriptions and source spans; base/large/newer architecture selected by benchmark |
| Assembly and rules | Python, Decimal, explicit parsers | Reproducible values and domain checks |
| Standalone persistence | SQLite + mounted file volume | One API process, one durable worker; no horizontally shared SQLite |
| Production persistence and scheduling | PostgreSQL + artifact storage | One authoritative job/lease store; defer an extra message broker |
| Production artifact storage | Shared durable filesystem initially | Mount the same namespace on workers; add an S3-compatible adapter for multi-node scale |
| Telemetry | Structured logs, OpenTelemetry, Prometheus-compatible metrics | Integrate with the customer's monitoring, with sensitive values excluded |

Docling provides offline model prefetching and configurable local artifacts; remote services require explicit enablement. Set local paths and disable remote services, then also enforce network policy. Disabling remote inference alone does not prevent first-use model downloads. [Docling offline configuration](https://docling-project.github.io/docling/usage/advanced_options/).

Docling's documented RapidOCR integration supports ONNX Runtime. Choose the exact OCR model/backend through configuration rather than inheriting changing package defaults. [OCR integration](https://docling-project.github.io/docling/concepts/OCR_native/).

pdfplumber is most appropriate for machine-generated PDFs. It is the cheap native path, not the scanned-page OCR engine. PDFium explicitly disallows concurrent calls across threads; use separate parser processes, including when separate documents are involved. [pdfplumber](https://github.com/jsvine/pdfplumber), [PDFium threading constraint](https://pypdfium2.readthedocs.io/en/stable/python_api.html#incompatibility-with-threading).

**Dependency compatibility is a first milestone:** resolve and lock a common Python/runtime version, initially testing Python 3.12 Linux x86-64. If Docling and GLiNER2 require conflicting runtimes, isolate extraction as a second local worker image without changing the API or canonical format. No specific untested package combination is declared production ready here.

## 5. PDF recognition and canonical representation

Inspect all pages. Check page count, dimensions, renderability, text coverage, invalid glyphs, duplicated text, reading order, and image regions without corresponding text. A page containing a text header and a scanned item table still needs OCR for the table. A hidden or damaged text layer must not automatically bypass OCR.

Use native text on pages/regions that pass quality checks. Render and OCR the rest, preserving the relationship between original page coordinates, rotation/deskew transforms, OCR pixels, and normalized boxes. Reconcile duplicate native/OCR text geometrically. Record which path supplied each token. Run table/layout analysis wherever the schema or page structure requires it, including native-text pages.

Start scanning experiments near 300 DPI, with explicit pixel and memory budgets; measure smaller text separately. Never render all pages at full resolution simultaneously. Separate a parser timeout from inference timeouts. Propose a 30-second/page parsing/OCR budget and 10-minute job budget for the pilot; tune from measured distributions. A timeout is an incomplete job, not a source of null-valued success.

The application-owned `DocumentIR` should contain:

- Document ID/hash, page count, pipeline/configuration versions, warnings, processing coverage, and logical-document boundaries.
- Pages with 1-based number, dimensions, orientation, immutable canonical text, and provenance.
- Tokens/spans with stable IDs, text, page-local half-open Unicode code-point offsets, normalized bounding boxes, engine, and OCR score when available.
- Blocks, key/value associations, and a reading-order graph.
- Tables with table/row/cell IDs, row and column spans, header links, continuation links, and geometric/text evidence.
- An explicit mapping from model input offsets to canonical spans, including inserted labels, separators, and repeated table headers.

Use normalized boxes `[left, top, right, bottom]` in `[0,1]`, origin top-left of the upright page. Keep transforms back to the original PDF. Artificial text inserted to guide extraction must never become source evidence. Preserve raw engine artifacts separately under the same retention policy.

## 6. Schema compiler and extraction policy

JSON Schema defines the payload shape; it does not define where values come from. Compile it to `FieldSpec` records containing the JSON Pointer, type, nullability, required status, description, constraints, semantic hints, and record scope. Then translate relevant fields into the extractor's own schema syntax. Do not pass arbitrary JSON Schema directly to GLiNER2.

### Supported first-release subset

Support an object root, `properties`, `required`, explicit `additionalProperties: false`, scalar types, nullable type unions, nested objects, bounded homogeneous arrays of scalars or objects, `enum`, `const`, numeric minimum/maximum, string length, array cardinality, and `format: date` / `date-time`. Support acyclic local `#/$defs/...` references with bounded expansion. Require `maxItems` for arrays and meaningful descriptions for extractable leaves. Descriptions on referenced definitions are supported; reject `$ref` siblings other than annotations in v1 to avoid ambiguous compilation.

Reject remote references, recursive references, `oneOf`/`anyOf`/`allOf`, conditionals, dynamic property schemas, arbitrary regex, unknown assertion keywords, and any array nested within another array's item subtree (including through an intervening object). Accept only documented annotations and the service's documented extension names. Return a 422 diagnostic identifying the unsupported schema path. If a caller needs a currently unsupported construct, it is a contract extension, not something to silently ignore.

Validate schema structure with `Draft202012Validator.check_schema`, then the stricter service subset. Enable format checking explicitly; the library does not automatically enforce all formats. Validate final serialized values against the original accepted schema. [jsonschema validation and format checking](https://python-jsonschema.readthedocs.io/en/stable/validate/).

Policies live outside the schema. Effective policy is the intersection of service, tenant, registered schema, and request permissions; a request cannot enable a tenant-forbidden capability. Field policy keys use exact JSON Pointers for scalars. Array item policies use a separate documented path pattern such as `/lineItems/*/quantity`; this is a service pattern, not an RFC JSON Pointer. Evidence always uses concrete pointers such as `/lineItems/3/quantity`.

Defaults: `allowGenerativeAI=false`, `allowCalculation=false`, `allowUnitConversion=false`, `requireSourceEvidence=true`, `onAmbiguousMatch=review`, and `allowPartial=false`. The only always-permitted transformations are explicitly documented lexical normalization and unambiguous typed parsing. Do not fill schema defaults or constants unless evidence supports the requested value, apart from an explicitly designated non-extracted metadata field in a future contract.

### Example invoice schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "invoiceNumber": {
      "type": ["string", "null"],
      "description": "Invoice identifier assigned by the seller; preserve leading zeros."
    },
    "supplierName": {
      "type": ["string", "null"],
      "description": "Company issuing this invoice, not the buyer or ship-to party."
    },
    "invoiceDate": {
      "type": ["string", "null"],
      "format": "date",
      "description": "Explicit invoice issue date, normalized to YYYY-MM-DD."
    },
    "currency": {
      "type": ["string", "null"],
      "description": "Explicit ISO currency code applying to the invoice total."
    },
    "totalAmount": {
      "type": ["number", "null"],
      "description": "Invoice grand total including tax, not subtotal or outstanding balance."
    },
    "lineItems": {
      "type": ["array", "null"],
      "maxItems": 1000,
      "description": "All billed product rows, in document order; exclude subtotal and tax rows.",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "properties": {
          "sku": {"type": ["string", "null"], "description": "Seller product code on this row."},
          "description": {"type": ["string", "null"], "description": "Product description on this row."},
          "quantity": {"type": ["number", "null"], "description": "Quantity billed on this row."},
          "unitPrice": {"type": ["number", "null"], "description": "Price per billed unit on this row."},
          "lineTotal": {"type": ["number", "null"], "description": "Printed extended amount on this row."}
        },
        "required": ["sku", "description", "quantity", "unitPrice", "lineTotal"]
      }
    }
  },
  "required": ["invoiceNumber", "supplierName", "invoiceDate", "currency", "totalAmount", "lineItems"]
}
```

Illustrative expected output from a synthetic invoice showing two rows, USD 40 subtotal, USD 4 tax, and USD 44 grand total:

```json
{
  "invoiceNumber": "INV-00042",
  "supplierName": "Harbor Parts Co.",
  "invoiceDate": "2026-11-18",
  "currency": "USD",
  "totalAmount": 44.0,
  "lineItems": [
    {"sku": "A-01", "description": "Steel brackets", "quantity": 2, "unitPrice": 15.0, "lineTotal": 30.0},
    {"sku": "B-02", "description": "Bolt pack", "quantity": 1, "unitPrice": 10.0, "lineTotal": 10.0}
  ]
}
```

This is a contract example, not a measured extraction result. JSON numbers do not retain a fixed display scale; consumers requiring `44.00` as text should request a decimal string. Use Decimal internally and a serializer/validator path that preserves decimal values; never round identifiers or route money through binary floats as an intermediate business calculation.

### Missing and incomplete results

`required` governs property presence, and nullability governs whether `null` is valid; they are different. [JSON Schema object semantics](https://json-schema.org/understanding-json-schema/reference/object).

| Condition | Payload behavior | Job outcome |
|---|---|---|
| Field confidently extracted and validated | Normalized value | Eligible for success |
| Field genuinely absent, nullable | `null`, evidence says `not_found` | Eligible for success unless business policy marks it critical |
| Field genuinely absent, optional and non-nullable | Omit property | Eligible for success unless business policy says otherwise |
| Required non-nullable field absent | No publishable payload | `review_required` |
| Conflicting or unreadable field | `null`/omit only in permitted partial result | `review_required`, or `partial` when explicitly enabled |
| Incomplete page/table processing | Never claim complete extraction | `review_required` or `failed` |
| Array reliably known to contain zero matching records | `[]` | Eligible for success |
| Array presence/completeness unknown | `null` if permitted in a partial candidate; never `[]` as a guess | Review |

Even a partial result must satisfy the accepted schema. A schema-invalid candidate is available only in diagnostics, clearly separated from `/result`. Nullability alone does not authorize automatic acceptance of ambiguous or unreadable fields. An array must be complete before release; the default partial policy can release a nullable array as `null`, not a plausible-looking subset of rows.

**Absence is a decision, not an empty model response.** Record `unresolved` when the model finds no candidate. Promote it to `not_found` only when (a) all relevant pages/regions were processed without unreadable, truncated, or conflicting content and (b) either an explicit source marker establishes absence, such as a correctly associated “not applicable,” or a field/profile-specific absence decision has passed held-out missing-field evaluation. Measure false absence separately from erroneous extracted values. For a new schema field without such calibration, no candidate means review, even if the schema permits null. A reviewer can establish absence. An unknown array becomes `[]` only with separately established zero-record evidence/completeness; otherwise keep it unresolved. The table's “genuinely absent” cases mean this acceptance policy has passed, not that software can prove arbitrary factual absence.

**Nested objects:** establish the parent role/block first. If present, construct the object and apply child rules. If the entire parent is accepted as absent, emit `null` when the object is nullable, otherwise omit an optional parent; a required non-nullable absent parent requires review. Do not synthesize a parent containing all-null children to hide an absent object. If parent presence is unresolved, require review or an explicitly permitted partial `null`/omission. Evidence attaches to the parent pointer when it is null/omitted; emit child evidence only for a materialized parent. The same rules apply to a nested object within a line-item record.

## 7. Extraction and table association

For scalar fields, generate candidates from labels, typed patterns, native key/value proximity, and GLiNER2 spans. Supply descriptions that preserve party roles and amount/date distinctions. Score with context, keep competing candidates, and deduplicate overlapping chunk results by source location. Selection requires field-specific calibrated thresholds, a top-candidate margin where useful, and acceptable recognition quality. Raw model/OCR scores are not probabilities of correctness.

Bound the combined text and field-schema token budget for the pinned checkpoint. Chunk by sections/rows with overlap and an explicit input-to-source map. Batch large schemas into field groups without losing parent context. Never silently truncate long documents or oversized records. Repeated equal values at different locations require role-aware selection; searching for the first matching substring is inadequate evidence mapping.

GLiNER2 supplies text spans and structured extraction features, but application code must reconstruct the caller's nesting and tables. Benchmark span extraction and structured records separately. Test the current boundary architecture only as a challenger to a pinned, reproducible baseline. Details and source-level constraints are in the [research assessment](research/gliner2-assessment.md).

The inspected base/large-v1 checkpoints have an eight-word-token span cap. Use short spans to identify a field/region, then recover longer addresses/descriptions from complete, geometrically coherent blocks or cells with an explicit assembly trace; if boundaries are uncertain, abstain. Their structured-record count head represents 0–19 instances per task/window. Segment rows first and extract within each row or bounded row group; never submit a 100-row invoice as one unbounded structured-record task. These limits are checkpoint/architecture specific, not limits of the public service schema. [Pinned checkpoint configs and decoder analysis](research/gliner2-assessment.md).

### Line items are a separate extraction problem

1. Detect each table, title, column header, cell, and row boundary using layout output and native geometry.
2. Map column meanings to requested row fields using header text, descriptions, units, and contextual candidates.
3. Create row instances before extracting values. Preserve cell IDs and explicit row membership.
4. Merge wrapped descriptions only with geometric/structural support. Do not merge rows solely because they have identical SKUs or amounts.
5. Join tables across pages using header consistency, column alignment, continuation cues, and document identity. Remove repeated headers from data while retaining their contextual evidence.
6. Distinguish subtotal, tax, freight, discount, and carry-forward rows from product rows. Never sort by SKU unless requested.
7. Check row count, unresolved cells, page coverage, and continuation completeness. Return review on uncertain joins or clipped tables.

For shipping documents, keep shipper/consignee/notify party and gross/net weights distinct. For packing lists, keep packages, cartons, product units, and pallet counts distinct. In v1, a package-with-items hierarchy requiring arrays inside arrays is rejected; a flat line-item schema can include an explicit package identifier when the document supplies one.

## 8. Evidence, validation, and human review

Each accepted value must have evidence sufficient to reconstruct it: concrete field pointer, raw text, span/cell IDs, page and boxes, engine/model revision, selected candidate score, decision-policy version, and normalization steps. A source match verifies presence, not semantic correctness; acceptance also checks field role and row membership.

For `/totalAmount`, evidence might identify `USD 44.00` in the grand-total block and a currency-aware parse to `44.0`. A derived line total, if calculation is explicitly permitted, references quantity, unit price, the operation, and any rounding policy; it is marked `derived`, never `extracted`. Model-created coordinates or evidence IDs must resolve to real canonical objects before use.

Validation layers:

1. Evidence span/box validity and reproducible normalization.
2. Type, locale, scale, date, unit, identifier, and enum constraints.
3. Semantic ambiguity, party role, table membership, and extraction coverage.
4. Registered domain checks, such as a compatible subtotal/tax/discount/freight equation or gross weight at least net weight.
5. Full output JSON Schema validation and result serialization round-trip.

Arithmetic checks are diagnostic unless an extraction policy authorizes derivation. Tax-inclusive prices, rounding, credit notes, and mixed currencies need explicit profiles; a generic equation must not reject every valid invoice. Do not interpret an ambiguous `$` as USD or `03/04/26` as a particular date without an explicit, recorded locale policy or source evidence.

The pilot includes an exception queue and a minimal review screen showing the page crop, candidate values, and reasons. Reviewers can accept/correct/reject fields and rows, with actor, reason, timestamp, and prior value retained. Corrections produce a new immutable result revision and rerun all validation; evidence distinguishes manual correction from machine extraction. Corrections are not automatically added to training data. A caller may opt to handle review outside this service via the evidence API.

## 9. API and job lifecycle

| Endpoint | Contract |
|---|---|
| `POST /v1/extractions` | Multipart `document` PDF, `schema` JSON, optional `options` JSON; durable acceptance returns 202 and job URLs |
| `GET /v1/extractions/{id}` | State, stage, warnings, validation issues, revision, and retry hints |
| `GET /v1/extractions/{id}/result` | Pure JSON matching the caller schema; 200 only when publication policy allows it |
| `GET /v1/extractions/{id}/evidence` | Field/row evidence, missing/ambiguous status, and model/policy versions |
| `GET /v1/extractions/{id}/diagnostics` | Authorized review data, including unpublished candidate payloads |
| `POST /v1/extractions/{id}/reviews` | Version-guarded human decisions; new result revision |
| `POST /v1/extractions/{id}/cancel` | Idempotent cancellation; prevents subsequent publication |
| `DELETE /v1/extractions/{id}` | Tenant-authorized deletion request with retention/legal-hold handling |
| `POST /v1/schemas` | Optional immutable named schema/version registration for repeat consumers |

`GET .../result` returns 409 with a machine-readable reason while pending, failed, or awaiting review, and 410 after expiry/deletion. Unknown or unauthorized IDs return 404. Admission failures use 413 for upload size, 415 for non-PDF, 422 for unsupported schema/document features, and 429 with `Retry-After` for quota saturation. Reject encrypted PDFs in v1; discoverable async parse failures appear as structured job errors.

```text
queued -> processing -> validating -> succeeded
                         |-> partial (only by policy and schema-valid)
                         |-> review_required -> validating -> succeeded
                         |-> failed
queued/processing/validating/review_required -> cancelled
terminal state -> expired/deleted tombstone
```

Stage names inside `processing` distinguish inspection, recognition, table reconstruction, and field extraction. Reviewer edits are allowed only against the current revision. Cancellation/deletion and result publication compete through guarded transactions; a late worker cannot resurrect a cancelled job.

`Idempotency-Key` is tenant-scoped. Store a fingerprint of PDF hash, canonical schema, effective policy, and client request options. Same key/fingerprint returns the same job; different fingerprint returns 409. Retain a key tombstone after payload deletion for the configured key lifetime. Proposed pilot key lifetime: seven days; document/result retention: 30 days; scratch: delete after each job. These are deployment settings, not regulatory retention conclusions.

An optional bounded synchronous wait can be added later, returning the existing job when the wait expires. Start with polling; webhooks are an optional later task using registered destinations, signed events, retries, and delivery IDs. EDI remains a transport adapter into the same job contract. Choose AS2/SFTP/message format and acknowledgement behavior per partner; an extraction result does not generically fit every X12/EDIFACT transaction.

## 10. Persistence, retries, and scaling

Use tables for `documents`, `schemas`, `jobs`, `job_attempts`, `stage_artifacts`, `result_revisions`, `field_evidence`, `review_events`, and `audit_events`. Include `tenant_id` in authorization predicates, unique keys, and object prefixes. Store large PDFs/images/IR in the artifact store, with checksums and metadata in the database.

Write uploads to a temporary object, verify size/hash, then make the durable object visible before committing the accepted job. A database failure can leave an orphan object; a sweeper removes unreferenced uploads after a grace period. Never return 202 for an upload that only exists in API memory.

For the first production scheduler, claim jobs transactionally using `FOR UPDATE SKIP LOCKED`, set a lease expiry and fencing token, then commit before expensive work. PostgreSQL documents `SKIP LOCKED` as useful for queue-like consumers; it does not itself implement durable job semantics. [PostgreSQL locking clauses](https://www.postgresql.org/docs/current/sql-select.html).

Workers heartbeat leases, checkpoint completed stages, and publish immutable artifacts. Completion updates require the current fencing token. Expired attempts are recoverable; stale workers cannot publish. Retry transient resource/storage failures with bounded backoff, initially three attempts. Unsupported/malformed inputs fail permanently. Quarantine exhausted jobs for operator inspection. Keep CPU thread pools and process counts bounded to avoid multiplying ONNX/PyTorch threads across workers.

Cache recognition by tenant, document hash, page range, parser/OCR/layout versions, and recognition settings. Cache extraction separately by canonical artifact hash, schema hash, effective policy, model revision, and calibration version. Never reuse across tenants by default. Model updates create new keys, not silent changes to old results.

Scale workers using queue age and utilization. Add a dedicated broker only if measured queue contention, fan-out, or orchestration complexity justifies it; its delivery remains at least once and requires the same idempotency protections. Multi-host workers require shared storage or an object store. Host-local Docker volumes cannot be treated as cluster-wide storage.

## 11. Docker delivery and offline operation

### Single-container appliance

One CPU image runs an API process and one worker under a small supervisor/init. SQLite job state, PDFs, and results live on a persistent `/data` mount. Frozen models live at `/models` read-only. The worker uses bounded parser subprocesses. Restart recovers pending jobs from the database. Expose one HTTP port; bind localhost for development. This profile has one writer/worker and is not an HA deployment.

### Production Compose profile

Run API, CPU worker replicas, and PostgreSQL as separate services; keep models and artifact storage explicit. A TLS reverse proxy fronts the API. The API does not load inference models. Optional GPU workers use a separate image/profile and internal queue routing. PostgreSQL and inference endpoints are never exposed publicly. Supply customer-managed secrets as mounted files or through their secret manager.

For HA, deploy multiple API/worker instances across hosts, a replicated database, and resilient shared/object storage with tested backups. Compose on one host offers repeatable deployment, not host-failure resilience. An existing on-premises orchestrator can run the same images; introducing Kubernetes is not a prerequisite to the first service.

### Release bundle

Ship pinned CPU image, optional GPU image, Compose configuration, migrations, model manifest, model files or a verified import bundle, notices/SBOM, example schemas, smoke-test PDFs, and deployment/recovery instructions. Record package versions, source revisions, model/tokenizer/config hashes, base-image digest, enabled extras, language assets, and licenses.

Prefetch on a controlled build machine; verify hashes and bake or mount the model bundle. Set Hugging Face offline flags where supported, configure every model/tokenizer to load local paths, and test with outbound network denied. A missing model must fail readiness clearly rather than downloading on first customer request. Disable telemetry and remote model-code execution where supported; audit model loading that uses pickle or other executable serialization.

GPU support requires compatible host drivers/runtime as well as container configuration. Measure accuracy again after precision changes or quantization. [Docker GPU reservations](https://docs.docker.com/compose/how-tos/gpu-support/).

## 12. Optional GPU and local generative fallback

First use a GPU to accelerate the same OCR/layout/extractive pipeline if profiling shows benefit. This preserves semantics more directly than adding another model family.

For a separate benchmark, evaluate a local model such as `Qwen/Qwen3-VL-8B-Instruct`, whose official card declares Apache-2.0, against difficult crops/tables and the same schemas. Its selection, runtime, quantization, context/image budget, and memory needs remain subject to a measured spike. [Official model card](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct).

If enabled, the VLM receives only bounded document regions and the required schema slice, has no tools/network, and returns candidate values with references. Validate references and semantics through the same pipeline. A visually read value that cannot be independently grounded remains review-required in the default evidence policy. Constrained output can improve syntax; it does not establish truth. Fallback may resolve low-confidence candidates but cannot silently overwrite accepted values or run when effective policy forbids generation.

## 13. Licensing and enterprise distribution

Commercial compatibility must be checked at three levels: application dependencies, model weights/config/tokenizers, and the complete container including OS libraries, fonts, and PDF engines. The repository's license does not cover every artifact automatically.

| Component | Observed upstream license position | Required release action |
|---|---|---|
| GLiNER2 code; base/large v1 checkpoints | Apache-2.0 declared in repository and model cards | Preserve licenses/notices; freeze exact code and checkpoint revisions; inspect dependency/encoder artifacts |
| Docling code | MIT | Retain copyright and license text |
| Docling model bundle | Card lists CDLA-Permissive-2.0 and Apache-2.0 | Record applicable grant for selected files and preserve its text; do not label all weights MIT |
| Docling layout Heron | Apache-2.0 model card | Pin weights/config and retain required notices |
| RapidOCR code and registered models | Apache-2.0; model notice distinguishes upstream ownership | Save model provenance/hash/notice; separately inspect dictionaries/fonts |
| pdfplumber | MIT | Preserve notice and inspect transitive dependencies |
| pypdfium2/PDFium | Wrapper and bundled binaries have separate licensing/notices | Include the actual wheel's license set and PDFium third-party notices |
| PyMuPDF alternative | AGPL/commercial licensing | Excluded from default stack pending a deliberate license choice |
| Optional model/runtime/storage | Artifact-specific | Complete the same review before enabling or redistributing |

Primary license references: [Docling MIT](https://github.com/docling-project/docling/blob/main/LICENSE), [Docling weights](https://huggingface.co/docling-project/docling-models/blob/main/README.md), [Heron](https://huggingface.co/docling-project/docling-layout-heron/blob/main/README.md), [RapidOCR model notice](https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md), [PDFium wrapper/binary licensing](https://pypdfium2.readthedocs.io/en/stable/readme.html#licensing), [PyMuPDF licensing](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright).

Apache-2.0 generally permits commercial use, modifications, and distribution without requiring the surrounding proprietary application to be open sourced. Distribution conditions include license/notice retention and notices of changes where applicable; there is no blanket warranty or trademark grant. This is a technical license assessment, not legal clearance of the final distribution. [Apache-2.0 text](https://www.apache.org/licenses/LICENSE-2.0).

Have the release owner approve the exact SBOM/model manifest and distribution notices. Internal deployment and shipping images to customers can create different compliance work. A permissive code license also does not establish rights to a public sample document or dataset.

## 14. Evaluation corpus and acceptance gates

### Start without private sample PDFs

Create a deterministic synthetic corpus with 60 source documents: 20 invoices, 20 packing lists, and 20 shipping documents/bills of lading. Use fictional parties and identifiers, at least five layout families per type, and ground truth created before rendering. Export each as native PDF, clean image-only PDF, and degraded/rotated scan, for 180 files. Keep all variants of the same source/template in the same split.

Generate typed expected JSON, absent/ambiguous field annotations, bounding boxes, and row membership. Transform ground-truth geometry together with scan rotation/warping. Include explicit missing fields, repeated amounts, leading-zero IDs, competing buyer/seller addresses, subtotal vs total vs balance, gross/net weights, partial shipments, wrapped descriptions, repeated SKUs, and two-page tables.

Use distinct layouts for development, calibration, and held-out testing, and hold out schema wording/names as well as suppliers. Reserve some templates authored independently of the extraction implementation. Synthetic ground truth is useful for correctness and regression, but cannot estimate real production accuracy by itself.

Add public forms/examples only with recorded URL, hash, publisher, access date, redistribution terms, and privacy review. Blank forms can be populated with fictional data but do not replace completed real-world documents. Do not commit unknown-license PDFs merely because they are downloadable. Before production, obtain representative authorized business documents and independently label them; double-review critical fields and disputed rows.

### Benchmark matrix

| Run | Pipeline | What it isolates |
|---|---|---|
| A | Native/OCR + typed rules and geometry | Non-model floor and recognition quality |
| B | Same recognition + GLiNER2 base | Incremental field-matching value |
| C | Same recognition + GLiNER2 large or boundary checkpoint | Quality/memory/latency tradeoff |
| D | Same fields + table-aware record association | Row correctness and completeness |
| E | Tesseract OCR challenger on difficult scans | Whether OCR dominates extraction errors |
| F | Candidate retrieval + trained/evaluated cross-encoder | Alternative if matching is the bottleneck |
| G | Local GPU VLM, optional | Benefit and cost of visual fallback |

Run A-D first. E-G are conditional experiments driven by error analysis. Use identical documents, schemas, scoring, splits, and CPU resource limits. Tesseract is a local Apache-2.0 OCR alternative. [Tesseract documentation](https://tesseract-ocr.github.io/tessdoc/).

Measure accepted-field precision, present-field recall, false acceptance on absent fields, document exact match, evidence/role correctness, row completeness and association, review rate, and automatic acceptance coverage. Count repeated line items as distinct records; matching by SKU alone can hide duplicated/lost rows. Report metrics by document family, template novelty, scan condition, and critical field, with confidence intervals. Separate recognition errors from matching, row grouping, normalization, and policy errors.

Engineering release gates are non-negotiable: every published payload passes its schema; every accepted direct value has valid source evidence; incomplete pages never masquerade as complete; generation is never invoked when forbidden; offline processing makes no external requests; isolation, crash recovery, cancellation, and restore tests pass.

Proposed business pilot targets, to be confirmed before production: at least 99.5% precision for automatically accepted critical fields, at least 95% recall on present critical fields, at least 99% row association accuracy, and at least 70% fully automatic document coverage. Evaluate these jointly so abstaining on everything cannot pass. These are targets, not claims about GLiNER2 or this service. Report whole-document exact match separately; high field accuracy can still produce poor full-document accuracy.

Size the real holdout from the risk target. With zero observed errors in roughly 600 independent accepted decisions, the rule-of-three approximation gives a 95% upper error bound near 0.5%; clustered fields within documents reduce independence. Use document/template-level bootstrap intervals and larger stratified samples where needed. A 180-file synthetic smoke corpus cannot substantiate an enterprise SLA.

## 15. Security and operations

Use customer OIDC/JWT validation with issuer/audience/key-rotation checks for production; scoped service keys may support a restricted pilot. Enforce tenant authorization for documents, schemas, jobs, evidence, review, cancellation, and deletion. A caller-supplied tenant ID never overrides authenticated identity. Test direct-ID guessing and cache isolation.

Reject non-PDF magic bytes, encrypted files, oversized page dimensions, embedded executable content processing, and unsupported schema references. Do not execute PDF JavaScript, extract attachments, fetch URLs mentioned in documents, or interpret schema descriptions as code. Apply per-tenant page/concurrency budgets and bounded image decompression. Treat optional VLM instructions embedded in documents as untrusted data.

Encrypt traffic and persistent storage under customer-managed policy; restrict scratch and model mounts. Keep documents, field values, and prompts out of routine logs. Audit data access, schema/policy/model revisions, reviewer decisions, and publication events. Retention/deletion must cover originals, crops, caches, results, replicas, and backup expiry; document the limits of immediate deletion from immutable backups.

Monitor queue age, stage p50/p95/p99, pages/sec, resident memory, OCR rate, exception rate, automatic acceptance coverage, storage growth, lease recovery, and sampled false accepts. Readiness means models and dependencies are available; liveness must not kill a worker simply because a large valid job is slow. Use canary model releases against a fixed golden set and retain the previous image/model bundle for rollback.

Proposed production availability objective: 99.9% API acceptance/status availability, separately measured from extraction quality and queue latency. Proposed recovery objectives: database/artifact RPO 15 minutes and RTO four hours. These require an HA/backup deployment and restore drills; they do not apply to the single-container profile automatically.

## 16. Capacity and cost planning

Use an initial CPU test host with 8 vCPU, 32 GiB RAM, and SSD storage as a planning starting point, not a minimum requirement or throughput promise. Measure peak memory per parser/model worker before increasing concurrency. Model binaries, rendered pages, and retained artifacts often dominate storage; size from measured bytes/document and retention.

At 100,000 documents/month and five pages/document, an evenly distributed 30-day load averages about 0.039 documents/sec and 0.193 pages/sec. At 1 million documents/month it averages 0.386 documents/sec and 1.93 pages/sec. Business-hour concentration and bursts can be much higher.

For recognition workers, plan `ceil(peak_pages_per_second / (measured_pages_per_second_per_worker * target_utilization))`, plus failure headroom. Size extraction separately using document rate, field count, chunk count, and measured latency. Verify sustained queue drain after a burst and under one worker failure. Start the pilot latency budget at p95 under 60 seconds for five-page native PDFs and under 180 seconds for five-page scans on the reference host; change this only with recorded benchmark evidence and business agreement.

Monthly cost is allocated host/GPU time + storage/backups + operations + review labor + error remediation. Include idle capacity required for availability. For example, 100,000 documents with 10% reviewed at two minutes each implies about 333 reviewer hours/month before rework. This arithmetic is illustrative, not a predicted review rate. Optimize cost per correctly completed document at the required precision, not cost per model call.

## 17. Delivery sequence and decision gates

| Milestone | Scope | Exit evidence | Indicative elapsed effort |
|---|---|---|---|
| 1. Compatibility and corpus | Lock local runtime/artifacts, license inventory, schemas and synthetic fixtures | Offline model load; valid fixtures; reproducible manifest | Week 1 |
| 2. Scalar vertical slice | PDF recognition, schema compiler, GLiNER2, evidence and JSON builder | Native and scanned invoice CLI/API examples with measured errors | Weeks 2-3 |
| 3. Repeated records | Tables, cross-page joins, packing/shipping schemas, calibration | Held-out row/completeness report and failure taxonomy | Weeks 4-5 |
| 4. Deployable pilot | Single image + Compose, durable jobs, auth, review, observability | Crash/offline/isolation tests; partner pilot | Weeks 6-8 |
| 5. Production qualification | Real-data evaluation, capacity, HA/restore, security/license closure | Business quality gates and operational acceptance | Weeks 9-12+ |

Planning estimate assumes two experienced engineers with part-time platform/security help and access to domain reviewers. Data availability and measured quality may extend it substantially. A demonstration can arrive earlier; production qualification cannot be scheduled around nonexistent real examples.

Stop or change direction if critical-field precision or table completeness remains below target on held-out data. Diagnose the failing layer before increasing model size. Candidate matching failures may justify fine-tuning; OCR failures justify recognition changes; broken table structure justifies layout work. Do not ship a larger model to hide an unresolved data/contract problem.

The [implementation backlog](superpowers/plans/2026-12-02-document-extraction.md) defines files, interfaces, dependencies, and verification for these milestones. The deliverable here is the researched plan; no extraction service or performance benchmark has been implemented or executed.
