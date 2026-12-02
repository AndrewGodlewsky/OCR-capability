# API and schema contract

`POST /v1/extract` accepts multipart `pdf` (maximum 25 MiB / 50 pages) and `schema` (UTF-8 JSON string, maximum 128 KiB).

```sh
curl -F "pdf=@examples/pdfs/invoice-native.pdf" -F "schema=<examples/schemas/invoice.json" http://localhost:8000/v1/extract
```

Use `curl.exe` in PowerShell. With authentication, add `-H "Authorization: Bearer YOUR_TOKEN"`. The UI token field keeps the token only in page memory.

Use a local Host (`localhost`, `127.0.0.1`, or `[::1]`, with optional port). Browser requests must have the same Origin; untrusted hosts, cross-origin and cross-site requests return 403 before document parsing. Originless local CLI clients are supported. Bearer-token rejection also precedes multipart parsing/storage. Responses carry `Cache-Control: no-store` and a restrictive script/style policy. The supplied Compose service publishes only IPv4 loopback; this is not a remote/reverse-proxy API configuration. See [privacy controls and their limits](security/privacy-audit.md).

Both completed extraction outcomes return HTTP 200. `accepted` includes a schema-valid `payload`; `needs_review` has `payload: null`. Both include `candidate`, `issues`, `evidence`, `pages` and `metadata`. Do not treat a review candidate as approved JSON. Issue records have `path`, `code`, `message`.

Evidence keys are concrete JSON Pointers. `page` is 1-based; half-open `start`/`end` Unicode offsets reference that page's canonical text. `bbox` is normalized `[left, top, right, bottom]`, origin top-left. `text`, `engine`, `method` and optional `ocr_score` accompany each value. OCR word boxes are approximate. The result contains document text and needs the same protection as the source.

Errors: 401 token, 413 body/file size, 422 schema/PDF, 429 busy workers, 500 worker failure, 504 timeout. There is no polling or durable job ID. Client retry repeats the work.

`GET /health` is unauthenticated availability, not an OCR/model readiness guarantee. `GET /v1/examples/{kind}/schema` and `/v1/examples/{kind}/{native|scanned|mixed}` serve fictional samples; token protection applies. Kinds: invoice, packing-list, shipping-document.

## Supported schema

- Root `type: object`; every object requires `properties` and `additionalProperties: false`.
- Maximum depth 5 (root = 1), 100 leaves. Nested objects supported.
- Arrays of flat objects only, with `maxItems` 1-1000; no nested/scalar arrays.
- For automatic table acceptance, every page must contain a complete matching header; cover/headerless continuation pages need review.
- Scalar types: string, number, integer, boolean. Nullable unions contain exactly one supported type plus null; objects/arrays may also be nullable.
- Assertions: required, enum, const, numeric inclusive/exclusive bounds, string lengths, minItems/maxItems, date/date-time formats. Formats are explicitly checked.
- Annotations: title, description, default, examples, $comment. `$schema`, if supplied, must be Draft 2020-12.
- Extension `x-labels`: 1-20 explicit printed aliases, <=120 characters each.

All requested fields must resolve for acceptance, even optional/nullable ones. Missing values never become inferred nulls or empty arrays. Defaults and constants do not create extracted facts.

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "reference": {
      "type": "string",
      "title": "Invoice Number",
      "description": "Identifier assigned by the supplier",
      "x-labels": ["Invoice No", "Invoice ID"]
    }
  },
  "required": ["reference"]
}
```

The baseline uses labels, not the semantic meaning of descriptions; descriptions feed the optional model experiment. Flexible label whitespace tolerates OCR dropping spaces, without correcting values.

Reject all references/definitions (including local), combinators, conditionals, regex, dynamic properties, recursive schemas, unknown keywords and unsupported formats. Never fetch schema references. This is narrower than the enterprise proposal (D003).

## Normalization

Strings preserve identifiers and leading zeros, trimming outer whitespace. Numbers accept a decimal point and optional thousands commas grouped in threes, with at most 15 significant digits; no currency/unit stripping or calculations. Use strings for greater precision. Booleans accept printed true/false or yes/no. Dates require ISO YYYY-MM-DD; date-times validate as RFC3339.

Rendering is capped at 20 megapixels/page at 216 DPI; recognized text at 100,000 characters/page and 1,000,000/document. Every scanned/mixed result and model suggestion requires review. Native acceptance is a heuristic spike result, not certification of business facts.

Additional conservative gates: one source span cannot resolve multiple requested roles; side-by-side scalar labels require review; requested table schemas must account for all physical header columns; uncertain summary/footer boundaries require review. Colons within normal aligned data cells are preserved. Numbers must also round-trip to the emitted JSON number without loss. These constraints reduce automatic coverage on otherwise legitimate documents rather than silently misassigning data.


## Best-effort schema/template endpoint

`POST /v1/extract-best-effort` accepts multipart `document` (PDF or single PNG/JPEG), exactly one `schema` or `template`, and optional `use_model=true`. Authentication, body bounds, concurrency and timeout controls are shared with the strict route. A completed request returns 200 with `status: best_effort`, `data`, `fields`, `containers`, validation, issues and recognized pages; `payload` is always null. Model use without server `DOCJSON_MODEL_DIR` returns 503.

The [best-effort contract](best-effort.md) defines template inference, field scores, alternatives, missing values, shared-evidence conflicts, proposal limits, caller threshold examples and CLI commands. Existing `/v1/extract` callers keep the strict contract above.
