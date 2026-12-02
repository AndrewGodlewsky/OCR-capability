# Dynamic best-effort extraction with field scores

The owner wants caller-defined JSON shapes and the best available value for each requested element, with uncertainty exposed so consumers choose their own thresholds. Prior authorization delegates routine spike design/implementation decisions and main pushes; proceed without another approval round.

## Approach

Add a separate best-effort response over existing recognition, label/table candidates and optional local GLiNER2. Keep the strict endpoint unchanged. Alternatives considered: wrapping every value inside a value/score object breaks the requested shape; changing strict acceptance to trust model scores contradicts measured errors. Choose a data object plus JSON-Pointer-keyed fields/containers metadata.

Inputs: PDF or single PNG/JPEG image plus exactly one explicit JSON Schema or example JSON template. Reuse bounded schema subset: root object, nested objects, arrays of flat objects,100 leaves/depth5. Templates infer scalar types; null means nullable string; a single object in an array defines repeated-row shape (not row count). Empty/multiple-prototype/nested arrays and unsupported JSON Schema features fail explicitly. Example values never become answers. No fixed invoice/packing field list.

Output: status best_effort, data in requested field structure, payload null, fields for every concrete scalar, containers for objects/arrays, original issues/pages/metadata, validation against requested schema. Unknown scalar/array values are null placeholders with missing status; this can intentionally violate nonnullable schemas and is reported. Never invent rows to satisfy minItems or example cardinality.

Selection: normalize and leaf-validate source-grounded model candidates; choose highest model score (stable source order on ties). Deduplicate equal normalized values; preserve up to four alternative values with evidence and disclose truncation/count. If no eligible model candidate, use a valid source-grounded baseline value with unavailable confidence. Mixed provider scores are not comparable, so do not treat native-text certainty as a score of1. Conflicts remain visible even though one candidate is selected. Unsupported model arrays remain baseline-derived and structure-unverified.

Field confidence: score is the raw GLiNER2 score when available, kind model_score, calibrated false; otherwise score null, kind unavailable. probability_correct is always null until separate holdout calibration exists. OCR score is a separate signal, not semantic confidence. Caller can filter on method-specific raw score, field validity, conflict and structure flags; no server-side business approval or threshold default. A null score never meets a numeric threshold. Containers/rows have unavailable confidence, not minimum/average child scores.

Model use is explicit. HTTP reads model path from server DOCJSON_MODEL_DIR, never caller paths; CLI accepts local model-dir. Missing configuration rejects explicitly. Model budget/unavailability during a job yields visible issue and baseline fallback, never claimed model coverage. Existing CPU, timeout, upload, offline and concurrency controls apply. Images decode directly to OCR in the isolated worker with 25 MiB/20 MP/single-frame limits and preserve the original input checksum; no intermediate PDF is created.

## Verification and limits

Tests: dynamic nested keys and escaped pointers; template values not copied; missing/null vs zero/false; arrays and incomplete rows; top/tied/conflicting candidates; invalid/invented spans and failed type assertions; no fabricated confidence; malformed/oversize inputs; image handling; HTTP/CLI paths; UI stale-result reset. Real CPU model/PDF/image runs, offline Docker, unchanged strict synthetic regression and new versioned best-effort evaluation of saved public outputs. Frozen original labels/results remain unchanged. Threshold sweeps on observed data are descriptive, not calibration.

## Review disposition

Preserve all label alternatives through opt-in collection; strict defaults still abstain on conflicts. Mark every field sharing a selected physical span ambiguous, with related pointers. Best-effort retains maximum overlapping-window scores; legacy suggest mode remains first-window. Explicit provider proposal threshold 0.5. Direct image OCR replaces the initial PDF conversion design to prevent expansion and killed-child file leakage. Async input reads use version guards and extraction is blocked during a pending load. Caught model failure fallback excludes whole-worker hard termination. These are correctness refinements within the owner's delegated design choices.
