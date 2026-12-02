# Caller-shaped JSON with per-field uncertainty

Best-effort mode returns the strongest available candidate for each requested field, plus scores, alternatives and evidence. You choose your field names and supported structure. Your application decides what to use; the service does not approve the result.

Use `POST /v1/extract-best-effort`, the `docjson best-effort` command, or select **Best effort with field scores** on the local upload page. The existing `/v1/extract` endpoint and strict acceptance behavior remain available.

## Request a schema or an example template

Supply exactly one `schema` or `template` JSON form field and a `document` upload (PDF, PNG or JPEG). `use_model=true` enables the optional local GLiNER2 component. It requires server setup; the default CPU image supplies baseline candidates with unavailable numerical confidence.

Example template:

```json
{
  "invoice_number": "",
  "supplier": {"name": ""},
  "total": 0.0,
  "paid": false,
  "items": [{"sku": "", "quantity": 0}]
}
```

Strings, numbers, integers and booleans define requested types. **Their values are never copied into the answer.** `null` means a nullable string, not a requirement to find a null. Use a full schema when type, printed title, semantic description, aliases, date format or constraints matter. Use `0.0` for a possibly fractional number; `0` requests an integer.

The single object inside a template array defines the repeated-row shape, not the number of rows. Empty arrays cannot tell the service what to extract, so they are rejected. Arrays with multiple prototypes are also rejected. A missing array returns `null` with a missing container status, not an assertion that there are no items.

Dynamic does not mean unrestricted JSON Schema: the spike still requires a root object, depth at most five, at most 100 leaves, nested objects and arrays of flat objects. References, recursive definitions, arbitrary unions/combinators, scalar/nested arrays and dynamic property schemas remain unsupported. Unsupported requests fail explicitly. There is no fixed list of invoice or shipping fields. Arbitrary names without meaningful titles/descriptions can be semantically ambiguous.

## Response contract

Illustrative excerpt; scores below are examples, not a reliability claim:

```json
{
  "status": "best_effort",
  "payload": null,
  "data": {"billing": {"reference": "INV-00042"}, "purchase_order": null},
  "fields": {
    "/billing/reference": {
      "value": "INV-00042",
      "status": "found",
      "method": "gliner2",
      "confidence": {
        "score": 0.94,
        "kind": "model_score",
        "calibrated": false,
        "probability_correct": null
      },
      "related_fields": [],
      "ambiguity_reasons": [],
      "alternatives": [],
      "alternative_count": 0,
      "alternatives_truncated": false,
      "evidence": {"page": 1, "start": 94, "end": 103, "text": "INV-00042"}
    },
    "/purchase_order": {
      "value": null,
      "status": "missing",
      "confidence": {"score": null, "kind": "unavailable", "calibrated": false, "probability_correct": null}
    }
  }
}
```

`data` contains only your requested business fields. Confidence metadata lives alongside it, keyed by escaped JSON Pointers: a key `a/b` is addressed as `/a~1b`, and a row cell as `/items/0/quantity`. Field names such as `confidence`, `data` or `score` cannot collide with this metadata.

Every selected scalar has a verified span in recognized page text and passes its scalar schema assertions. `found` means a candidate exists without a detected conflict, not that it is factually correct. `ambiguous` means different candidate values, a preserved baseline conflict, or a selected source span shared by multiple requested roles. `related_fields` identifies peers sharing a span. Up to four distinct alternatives are retained; counts and truncation are explicit.

Missing scalar values become `null` placeholders even if the requested schema disallows null. `validation.valid` and `validation.issues` report whether the completed data conforms to that schema. A schema-valid result can still be wrong. The service never adds rows merely to satisfy `minItems`.

`containers` describes objects, arrays and concrete row objects. Their confidence is unavailable; detected table structure and completeness are unverified. Child scores are not averaged or minimized into a misleading row/document confidence. Empty/unresolved array candidates are marked missing with unknown completeness. Repeated rows stay distinct and ordered.

## How selection and scores work

1. Collect grounded label/table candidates and, when enabled, local model suggestions. Strict label conflicts remain available in this mode instead of disappearing.
2. Normalize and validate each scalar candidate. Reject invented spans and values that violate the requested scalar type/constraints.
3. Select the highest raw model score among eligible values. Overlapping windows retain the maximum score for the same physical span. Equal scores use physical page/start/end order. Equal normalized values are deduplicated without combining their scores.
4. If no eligible model suggestion exists, use a valid baseline candidate in source order. It has **no numerical semantic confidence**. OCR confidence is exposed separately in `signals.ocr_score` when available; it is not substituted for field correctness.
5. Preserve conflicts and structure warnings regardless of which value wins. `payload` always remains null in best-effort mode.

GLiNER2's raw score lies between zero and one but is **not a calibrated probability of business correctness**. A score of `0.99` does not mean 99% accuracy. The provider currently proposes candidates above its fixed 0.5 proposal threshold, reported in `model.proposal_threshold`. Setting a client threshold below that floor cannot recover lower-scored model-only candidates. Other model limits remain 20 scalar fields, ten pages and 25,000 recognized characters; arrays use the separate baseline table extractor.

Caught model errors or explicit budget rejections return a visible `model_unavailable` issue and baseline fallback. A whole-job timeout/CPU-limit/OOM termination returns an error with **no result**; it cannot promise a partial baseline. HTTP returns 503 if model use is requested without `DOCJSON_MODEL_DIR` configured.

## Apply your own policy

This function illustrates a caller-controlled filter, not a recommended production threshold:

```python
def eligible_field(field, minimum_model_score):
    confidence = field["confidence"]
    score = confidence["score"]
    return (
        field["status"] == "found"
        and not field["related_fields"]
        and confidence["kind"] == "model_score"
        and score is not None
        and score >= minimum_model_score
    )


# Choose thresholds separately for your fields and business consequences.
field = result["fields"]["/billing/reference"]
if eligible_field(field, thresholds["/billing/reference"]):
    candidate_reference = result["data"]["billing"]["reference"]
```

Use field metadata, validation, source review and container completeness together. This scalar filter does not approve a table or an entire transaction. Unknown confidence never satisfies a numeric threshold. Different providers' scores must not be compared directly. Production probability thresholds require a separate calibration set and supplier/layout holdouts; that work remains open.

## Measured threshold behavior

We replayed the previously observed public model outputs through this contract on the same 61 scalar fields. This is an in-sample diagnostic, **not calibration or a new holdout**. The replay cannot recover higher overlapping-window scores or conflicting label candidates discarded by the old adapter; fresh best-effort jobs preserve those. It does apply the current per-field validity and shared-span checks. No original benchmark truth or result was changed.

| Raw model cutoff | Additional conflict filter | Selected / 61 | Correct | Wrong |
|---|---|---:|---:|---:|
| 0.50 | None | 59 | 25 | 34 |
| 0.95 | None | 51 | 22 | 29 |
| 0.99 | None | 40 | 21 | 19 |
| 0.95 | Require unambiguous field | 17 | 15 | 2 |
| 0.99 | Require unambiguous field | 15 | 14 | 1 |

The high-score errors demonstrate why a universal cutoff is insufficient. Conflict checks help on these observed cases while reducing coverage; even the strictest listed combination still has an error. Two fields have no schema-valid selected model value and are excluded from numerical thresholds. [Machine-readable replay](benchmarks/best-effort-v1.json) records inputs and projection-code hashes. The replay command needs the original ignored raw artifacts: `uv run --project spikes/baseline --extra gliner python -m bench.best_effort --out artifacts/best-effort/new-replay.json`.

## Run it

```sh
uv run --project spikes/baseline --extra gliner docjson best-effort --document examples/pdfs/invoice-native.pdf --template examples/best-effort/template.json --out artifacts/best-effort/template-result.json
uv run --project spikes/baseline --extra gliner docjson best-effort --document examples/pdfs/invoice-native.pdf --schema examples/best-effort/schema.json --model-dir models/gliner2-base-v1 --out artifacts/best-effort/model-result.json
```

A [recorded synthetic response](benchmarks/best-effort-example.json) shows the actual output. The second example uses custom nested names (`billing.reference`, `billing.amount_due`) with printed titles and descriptions. CLI exit zero means a completed best-effort response, not accepted data. `--model-dir` is optional; without it numerical confidence remains unavailable.

For HTTP, use `curl.exe` on PowerShell:

```sh
curl -F "document=@examples/pdfs/invoice-native.pdf" -F "template=<examples/best-effort/template.json" http://localhost:8000/v1/extract-best-effort
curl -F "document=@examples/pdfs/invoice-native.pdf" -F "schema=<examples/best-effort/schema.json" -F "use_model=true" http://localhost:8000/v1/extract-best-effort
```

To enable the model in Docker after explicitly downloading the weights:

```sh
uv run --project spikes/baseline --extra gliner python scripts/download_model.py
docker compose -f compose.yaml -f compose.model.yaml up --build -d
```

The optional profile mounts the verified bundle read-only, uses CPU and allows 6 GB RAM. The normal profile remains 4 GB and does not include model inference dependencies. Build/setup may download packages and weights; requests never download them. See [deployment](deployment.md) for isolation and networking limits.

PNG/JPEG processing checks 25 MiB, 20 megapixels and a single frame before OCR, applies EXIF orientation and composites transparency on white. Direct OCR avoids expanding a camera JPEG into a large intermediate PDF and leaves no converted private file behind after worker termination. Image coordinates refer to the oriented image. PDFs retain the existing 50-page/render/text limits. Neither mode establishes handwriting accuracy or repairs the known complex-table limitations.
