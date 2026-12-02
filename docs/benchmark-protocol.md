# Public-document benchmark protocol

Prepared before running the external corpus, December 2, 2026. Frozen extractor baseline: `a9b5ee1`. Do not tune production extraction code while measuring this corpus.

## What this benchmark answers

Where does the present self-hosted CPU pipeline extract correct business facts, where does it fail, and what does the optional local model add? This is an external-source stress benchmark, separate from the nine synthetic development fixtures. Publicly downloadable examples are not a statistically representative customer workload.

Three researchers independently acquire and annotate invoices, logistics documents and intrinsically complex PDFs. Sources, publishers, original file hashes, page counts, complexity features, rights observations and field-level source evidence are recorded. Facts are labeled before researchers see extractor output. A second annotation review checks the labels before the run is frozen.

## Corpus and rights

- Prefer populated PDFs from first-party publishers; count publisher-generated samples separately from actual public records.
- Distinguish standalone documents, annotated teaching examples, blank forms and guides containing an embedded sample. Do not inflate the business-document score with manuals or blank templates.
- Keep original downloads and raw results under ignored `artifacts/`. Public accessibility does not establish redistribution permission. Commit source URLs, checksums, factual annotations and findings; do not upload the PDF corpus to GitHub.
- Document download failures and rights uncertainty. A refetched file with different bytes is a different input, even if its URL is unchanged.
- Derive controlled scan/noise/rotation variants only after source truth is frozen. Retain their parent source group; variants are not independent new documents or publishers.

## Labels and schemas

Request meaningful business fields, including complete ordered tables where feasible. A selected schema need not request every possible fact, but a requested table is fully annotated, not sampled rows. Expected facts come from visual inspection of the original page, supported by raw native text where available. Dates may remain printed strings; numeric values are normalized only when unambiguous. No constants/defaults encode the answer.

The primary schema includes descriptive field names and printed label titles. This is a deliberately label-assisted test of the current adapter, not zero-configuration extraction. Do not add aliases or alter labels after seeing predictions. Record any annotation correction with evidence and version it; do not silently overwrite a scored gold set.

Freeze source, schema and truth hashes before extraction. Record source grouping and review status. Hold the extraction implementation fixed for the run. Once observed, this corpus is a regression/development set for future changes, not an untouched holdout.

## Metrics

- **Strict candidate field recall:** correct requested leaf values / all requested leaf values. Missing and wrong values count against it, even when the document needs review.
- **Strict candidate precision:** correct requested leaf values / all returned leaf values. Extra/unrequested values and wrong values reduce precision.
- **Wrong versus missing:** report separately; a missing/null confusion must never count as a correct prediction. Numeric JSON equivalence is allowed; booleans are not numbers.
- **Exact candidate:** every requested value and array row matches, with no extras.
- **Ordered row exact match and row counts:** measure table structure separately from scalar headers. Repeated rows remain separate instances.
- **Automatic coverage:** accepted outcomes / attempted documents. **Wrong acceptance:** accepted payload differs from complete expected payload.
- **Operational outcome:** exception, timeout, unsupported input or review; none silently disappears from the denominator.
- **Evidence integrity:** each returned leaf has a source span matching canonical recognized page text. This is not OCR accuracy or proof of semantic correctness.
- **Latency:** one cold worker per case; report wall time and pipeline time separately, median and observed tail, with hardware/runtime details. This is not a production SLA or sustained-load benchmark.

Report source originals separately from transformed variants and non-standalone controls. Break results down by family, complexity, native/raster content and explicit challenge features. Include zero-coverage strata.

## Optional GLiNER2 comparison

Use the same frozen source text and semantic fields on a predeclared diverse subset. Report scalar top-candidate accuracy, whether the correct answer appears anywhere among suggestions, missing/wrong suggestions, runtime and budget failures. A correct answer somewhere in a long list is not a successful JSON payload. Model outputs remain unapproved, and arrays are outside this scalar experiment. Do not compare its scalar-only score to the baseline's table-inclusive score.

## Feasibility decision

No production pass/fail percentage is invented after seeing results. The report must explain which documented constraints dominate failures, whether improvement needs schema adaptation, OCR, layout/table understanding, semantic modeling or a different approach, and which business claims still require authorized real-supplier holdouts. Preserve failure examples and do not lower acceptance gates just to improve coverage.
