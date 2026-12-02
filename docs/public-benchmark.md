# Public PDF benchmark: feasibility findings

**The service runs locally, but its current extraction approach is not adequate for general business documents.** Across 24 public originals, no complete candidate matched the requested JSON. A regular digital invoice worked well at the item-row level; stacked shipping fields, wrapped tables, scans and document packets exposed substantial gaps. GLiNER2 improved scalar coverage but introduced many wrong top suggestions. Continue as a focused research spike, not a production rollout.

Measured December 2, 2026. Extractor frozen at `a9b5ee1`; annotations committed in `89a6552` before predictions. [Protocol](benchmark-protocol.md), [source catalogue](../bench/frozen.json), [baseline results](benchmarks/public-baseline.json), [variant results](benchmarks/variants-baseline.json), [model comparison](benchmarks/model-comparison.json).

## What we tested

Three research agents collected and visually annotated 24 original PDFs from 22 publishers. A different agent reviewed every requested fact and complete table. The frozen set contains 486 requested values, including 58 complete ordered rows across 14 tables, over 102 physical pages. One obscured field was excluded before prediction. A printed invoice-number conflict remains explicitly scoped and documented in the [adjudication](../bench/audits/adjudication.json).

There are 23 publisher-created samples and one actual public redacted EPA packet. Separate cohorts contain 16 standalone documents, five instructional or duplicate-panel examples, and three packets (14, 18 and 46 pages). Nine originals were rated medium complexity and 15 high before scoring. Existing nine fictional development fixtures supply the simple known-template comparison; they are not part of this public score. Ten derived tests reuse four originals and are never counted as independent sources.

Challenges include stacked and side-by-side fields, wrapped descriptions, repeated item IDs, multi-line headers, subtotal sections, watermarks, barcodes, blank pages, bilingual labels, German number formats, rupee symbols, stamped/handwritten annotations, image-only scans and mixed-document packets. We label selected business facts, not every fact in every PDF. A requested table includes all its visible populated rows. Schemas provide meaningful names and printed label titles: this is label-assisted extraction, not a zero-configuration test.

## Baseline results

| Measure | Observed result |
|---|---:|
| Complete correct candidates | 0 / 24 |
| Automatically accepted documents | 0 / 24 |
| Requested values matched | 77 / 486 (15.8%) |
| Requested values wrong / missing | 101 / 308 |
| Extra returned leaf slots | 54 |
| Candidate precision | 77 / 232 (33.2%) |
| Header/scalar facts matched, excluding tables | 15 / 156 (9.6%) |
| Correct returned header/scalar facts | 15 / 17 (88.2%) |
| Complete ordered rows correct | 5 / 58 (8.6%) |
| Complete tables correct | 1 / 14 |
| Timeouts / worker failures | 0 / 24 |

All documents required review and all `payload` values were null. **Zero wrong acceptances at zero acceptance coverage is not evidence of production safety.** The row and whole-document results are more useful than individual-cell matches for transaction automation.

Precision counts leaf slots, including four returned empty arrays; the other 228 returned values had exact spans in recognized text. Every span-integrity check passed, despite many wrong business values. Span integrity proves the offset refers to recognized text, not that OCR or field/row association is correct. Repeated identical values can also match by coincidence after a row shifts: the Parseur case has six such matches and zero complete correct rows. Overall document-macro field recall is 16.7%, so the conclusion does not depend solely on weighting the large table heavily.

| Cohort | Documents | Correct requested values | Complete candidates | Complete ordered rows |
|---|---:|---:|---:|---:|
| Standalone | 16 | 73 / 420 (17.4%) | 0 | 4 / 55 |
| Annotated / duplicate panels | 5 | 4 / 46 (8.7%) | 0 | 1 / 3 |
| Packet stress | 3 | 0 / 20 (0.0%) | 0 | 0 / 0 |

Medium-complexity originals matched 45/145 values (31.0%); high-complexity originals matched 32/341 (9.4%). Those are descriptive strata in a convenience sample, not calibrated difficulty or production accuracy estimates. Bills of lading matched 0/39, packing lists 7/84, other shipping documents 0/16, and invoices 70/347. Full publisher/feature breakdowns remain in the machine-readable report.

## Where it is strong, and where it fails

| Observed behavior | Evidence | Consequence |
|---|---|---|
| Regular native rows and explicit labels can work | ExamplePDF: 19/23 values and all four item rows correct; KChain: four inline scalar fields correct | Keep the simple path as a cheap baseline; neither document was fully correct |
| Reading text does not establish label/value association | Clean native ovrseas and Packlistly shipping documents return few or no useful fields | Add spatial field and party-role modeling; better OCR alone cannot solve this |
| Physical lines are confused with business rows | Parseur returns 20 rows for 18; Packlistly packing returns 12 for four; KChain returns two for one | Reconstruct wrapped rows, headers and continuations before trusting line items |
| Scan conversion can destroy a previously successful table | ExamplePDF native has four correct rows; 216-DPI scan and 150-DPI blur variants recover none | Preserve native text when safe; evaluate OCR/layout handling for pale headers |
| Confident OCR and valid spans can still be wrong | Simply Edit PDF loses spaces in two scalar values; Parseur misreads a position digit despite a high score | Keep source-linked review; scores are not business confidence |
| Packets cost time without solving document selection | EPA 46-page packet takes 142.3s and returns none of four selected facts | Segment packets and identify the relevant document before field extraction |
| Ambiguity can disappear during recognition | Parseur prints two different invoice numbers; OCR turns the large heading into the other number | The current run does not demonstrate conflict detection |

Detailed independent analyses: [invoices](research/invoice-failure-analysis.md), [logistics](research/logistics-failure-analysis.md), [complex documents](research/complex-failure-analysis.md). European dates/amounts were often requested as strings and failed before normalization; do not misdiagnose those failures as numeric parsing problems.

## Controlled transformations

Three originals each received a 216-DPI raster version, a 150-DPI grayscale/blur version, and a clockwise 90-degree version. A fourth source, the EPA packet, had its invoice page isolated. These ten tests are correlated derivatives, not ten new sources. All required review; 20/199 values matched, no candidate was exact, and no complete ordered row matched. The isolated EPA page took 6.0s instead of 142.3s for the packet but still recovered none of the four baseline fields.

| Derived case | Correct values | Correct rows | Wall seconds |
|---|---:|---:|---:|
| invoice-tcpdf--scan216 | 5/18 | 0/2 | 5.58 |
| invoice-tcpdf--lowres | 5/18 | 0/2 | 5.53 |
| invoice-tcpdf--rotated | 2/18 | 0/2 | 5.18 |
| invoice-examplepdf--scan216 | 3/23 | 0/4 | 5.10 |
| invoice-examplepdf--lowres | 3/23 | 0/4 | 4.08 |
| invoice-examplepdf--rotated | 2/23 | 0/4 | 4.51 |
| logistics-ovrseas-bill--scan216 | 0/24 | 0/3 | 5.85 |
| logistics-ovrseas-bill--lowres | 0/24 | 0/3 | 5.58 |
| logistics-ovrseas-bill--rotated | 0/24 | 0/3 | 5.72 |
| complex-epa-redacted--page2 | 0/4 | 0/0 | 5.98 |

The [v2 variant manifest](../bench/variants-v2-frozen.json) is the scored version. The first catalogue is retained as unscored history: it inherited misleading `native_text` tags after rasterization. No truth values changed. Regeneration uses fresh asset directories. PDFium page import may generate different document IDs, so a regenerated page has a newly recorded checksum even when its visible content is equivalent.

## What local GLiNER2 adds

The ten-case subset was declared before baseline output. It contains nine originals plus the isolated EPA invoice, with 61 scalar fields and no table reconstruction. Both methods use the same schema and baseline-recognized text. GLiNER2 2.2.0 uses the pinned base-v1 CPU bundle; revision is recorded in every case report. Highest model score selects the top candidate; the unchanged baseline type normalization is applied. There is no currency stripping, locale guessing or post-result schema editing.

| Same 61 scalar fields | Label baseline | GLiNER2 top suggestion |
|---|---:|---:|
| Correct | 7 | 25 |
| Wrong | 0 | 36 |
| Missing | 54 | 0 |
| Recall | 11.5% | 41.0% |
| Precision among returned answers | 100% (only seven answers) | 41.0% |

The correct value appeared somewhere among suggestions for 38/61 fields (62.3%). There were 226 suggestions in total, only 51 exactly correct (22.6%); some correct values occur multiple times. A correct option in a list does not mean the model selected it. No model worker or token-window failure occurred. All model suggestions remain unapproved.

| Case | Baseline correct scalars | Model top correct | Correct somewhere in suggestions | Model seconds |
|---|---:|---:|---:|---:|
| invoice-examplepdf | 3/7 | 6/7 | 7/7 | 9.52 |
| invoice-sliced | 0/6 | 4/6 | 4/6 | 10.22 |
| invoice-tcpdf | 0/6 | 5/6 | 5/6 | 11.57 |
| invoice-sectiontotal | 2/6 | 3/6 | 5/6 | 11.18 |
| logistics-ovrseas-bill | 0/6 | 0/6 | 1/6 | 13.94 |
| logistics-exportdoc-packing | 2/6 | 2/6 | 3/6 | 11.39 |
| complex-filedone-scan | 0/6 | 1/6 | 3/6 | 12.20 |
| complex-parseur-stamped | 0/7 | 2/7 | 5/7 | 30.06 |
| complex-german-duplicate | 0/7 | 1/7 | 4/7 | 25.86 |
| complex-epa-redacted--page2 | 0/4 | 1/4 | 1/4 | 11.74 |

This is evidence that the tested local adapter can help propose header fields for review, with a substantial error cost. It is not a comparison at matched precision/automatic coverage, a test of every GLiNER2 capability, or a claim that a different checkpoint/fine-tuning would behave identically. It does not turn GLiNER2 into a PDF layout or table parser. Model timing is reported separately below; each case reloads the model and excludes PDF recognition/OCR because it reuses baseline text.

## Hardware and timing

Windows 11, Python 3.12, Intel Core Ultra 9 285K (24 logical CPUs), approximately 32 GiB installed RAM. Sequential single-document workers used the existing two-thread OCR settings; GLiNER2 used two PyTorch threads. The host was not a dedicated benchmark appliance and the public run was not constrained to the Docker profile's four CPUs/4 GB. These numbers are not an SLA, concurrency benchmark, peak-memory measurement or a minimum hardware specification.

Originals: median 3.99s, observed p95 52.97s, maximum 142.33s. Standalone originals: median 0.31s, maximum 12.35s. Native-only cases matched 40/196 values across ten documents; OCR-only cases 34/274 across twelve; mixed-route cases 3/16 across two. Across 102 pages, 89 used OCR and 13 native text. The conservative routing sends any page containing an image, including a logo, through OCR; source format and actual processing route are different concepts.

GLiNER2 spent 147.7s across ten cold model workers (roughly 9.5-30.1s each), excluding earlier recognition. CPU execution is feasible operationally in this experiment; extraction quality is the current limiting factor.

## Decision and next experiments

1. Keep the service and benchmark as the test platform. Preserve the failed cases and review gates; do not deploy the present extractor as unattended invoice/shipping automation.
2. Prioritize spatial field/party association and full table reconstruction. Compare the current baseline with a locally hosted layout/table parser on wrapped descriptions, multiline headers, watermark intersections and continuations. Measure complete ordered rows and document correctness, not just recognizable words.
3. Evaluate native/scan routing, pale-header preservation and rotation correction. Avoid discarding reliable native text solely because a logo exists, while still detecting raster tables. Prove this on separate cases before changing acceptance.
4. Use GLiNER2 as one scalar-candidate option and compare alternatives at matched precision/coverage. Select thresholds on a development set, then evaluate once on supplier/layout holdouts. A larger model or GPU is an untested hypothesis, not the default remedy.
5. Add packet segmentation and source-page review/correction. Measure reviewer time and residual errors; partial suggestions may have value even when automatic posting does not.
6. Obtain authorized customer documents, split by supplier/layout, and agree critical-field tolerances before testing. Public samples are mostly demonstrations; no production accuracy, labor saving or ROI follows from this set.

The original `D003` decision deferred stronger layout processing until evidence justified it. This benchmark now provides that evidence. This extension deliberately measures the frozen extractor instead of tuning it on the same test answers. Follow-on implementation remains tracked in [the roadmap](roadmap.md).

## Reproduce

This report measures historical extraction code. Later best-effort work intentionally changes the source hash. Use commit `0247487` in a separate checkout for the original commands below; do not disable or rewrite the frozen-code guard. For example: `git worktree add --detach ../docjson-baseline 0247487`, then run from that checkout. Source assets/model weights are not shared automatically with a new checkout. The [best-effort extension](best-effort.md) has a separate response and a descriptive replay, not a replacement of this baseline.

Source PDFs and raw recognized text are stored locally under ignored `artifacts/`; summaries, factual labels, source URLs and hashes are committed. Public access does not grant redistribution rights. One FileDone source declares CC0; other PDFs are not redistributed. Review the source-specific notes in [invoice research](research/public-invoices.md), [logistics research](research/public-logistics.md), and [complex-source research](research/public-complex.md).

```sh
uv sync --frozen --python 3.12 --extra gliner
# Explicit internet setup; refuses source-byte drift:
uv run --extra gliner python -m bench.fetch
# Retain earlier outputs: choose fresh paths each run.
uv run --extra gliner python -m bench.run --out artifacts/benchmark/public-new.json
# Rebuild derivatives from verified originals, recording new hashes:
uv run --extra gliner python -m bench.variants --out artifacts/benchmark/variants-new-manifest.json
uv run --extra gliner python -m bench.run --manifest artifacts/benchmark/variants-new-manifest.json --out artifacts/benchmark/variants-new.json
# Optional explicit model download, then scalar comparison:
uv run --extra gliner python scripts/download_model.py
uv run --extra gliner python -m bench.model --reports artifacts/benchmark/public-new.json artifacts/benchmark/variants-new.json --manifests bench/frozen.json artifacts/benchmark/variants-new-manifest.json --out artifacts/benchmark/model-new.json
```

The optional GLiNER packages are only needed for model inference; they are retained in these commands to avoid removing an already installed optional environment. Setup needs internet; baseline/model runtime uses local assets. The public run above took place on Windows. The Docker suite separately checks offline operation; it does not rerun all third-party sources in CI. A [three-public-document offline smoke check](benchmarks/offline-smoke.json) also completed under four CPUs/4 GB with the same field counts; it is not a repeat of the full corpus.

The German example comes from a dynamic URL. Sites may change or withdraw PDFs; a changed hash is a setup failure, not permission to substitute bytes under old gold. Keep an authorized local copy if exact reproduction matters. Download availability is distinct from extraction failures. The runner validates source/catalogue/schema/truth/code hashes before inference; an invalid corpus aborts rather than reporting a misleading partial aggregate. A worker failure on a valid case stays in the denominator. A model comparison requires complete recognized baseline inputs with matching document/schema hashes.

Fresh clones can run all scoring/manifest tests without third-party downloads. New extractor code requires a new versioned experiment because the current manifest checks its exact source hash. Once observed, this corpus is development/regression evidence, not a future untouched holdout. Select new supplier/layout holdouts for any improvement claim.

## Per-original source ledger

All results below required review. Field counts include requested table cells; ordered rows require every requested cell and position to match. Source pages may change: frozen hashes, titles, rights notes and field-level evidence are in the catalogue.

| Original / source | Cohort | Pages | Correct values | Correct ordered rows | Seconds |
|---|---|---:|---:|---:|---:|
| [complex-filedone-scan](https://filedone.ai/sample-files/sample-scanned-invoice.pdf) | standalone | 1 | 0/36 | 0/6 | 5.25 |
| [complex-parseur-stamped](https://parseur.com/samples/sample-invoice.pdf) | standalone | 2 | 11/133 | 0/18 | 12.35 |
| [complex-gvsu-import](https://www.gvsu.edu/cms4/asset/E3BF6FFC-E2F3-2185-38E8722D44B1DC58/3_sample_commercial_invoice%282%29.pdf) | annotated_example | 1 | 0/7 | 0/0 | 0.34 |
| [complex-pitney-bilingual](https://www.pitneybowes.com/content/dam/support/general/en_CA_Support_Images/pb_inc_sample.pdf) | annotated_example | 1 | 0/6 | 0/0 | 9.62 |
| [complex-german-duplicate](https://online-billing-service.com/sample-invoice-pdf/invoice-2x-on-a4-eur-german.pdf) | annotated_example | 1 | 0/7 | 0/0 | 10.40 |
| [complex-kchain-trade](https://kchain.solutions/showcase/templates/template-commercial-invoice.pdf) | standalone | 1 | 9/13 | 0/1 | 0.29 |
| [complex-epa-redacted](https://www.epa.gov/system/files/documents/2025-09/07rr-25-r5-complaint_mfr_redacted.pdf) | packet_stress | 46 | 0/4 | 0/0 | 142.32 |
| [invoice-sliced](https://slicedinvoices.com/pdf/wordpress-pdf-invoice-plugin-sample.pdf) | standalone | 1 | 4/11 | 0/1 | 4.29 |
| [invoice-belgium](https://erechnung.belgium.be/sites/default/files/TESTcase01%20-%201.0%20Minimal%20invoice.pdf) | standalone | 3 | 3/8 | 0/0 | 2.10 |
| [invoice-tcpdf](https://tcpdf.org/files/examples/E001_invoice.pdf) | standalone | 1 | 5/18 | 0/2 | 0.31 |
| [invoice-sectiontotal](https://sectiontotal.com/guides/pdf/it-msp.pdf) | standalone | 1 | 6/31 | 0/5 | 0.31 |
| [invoice-nyu](https://isaw.nyu.edu/guide/finance/forms-docs/sample-vendor-invoice/at_download/file) | standalone | 1 | 1/10 | 0/3 | 0.30 |
| [invoice-examplepdf](https://examplepdf.com/assets/pdf/examples/invoice-sample.pdf) | standalone | 1 | 19/23 | 4/4 | 0.28 |
| [invoice-freshbooks](https://fbstaticprod-uploads.freshbooks.com/Newsletter-2025/FreshBooks-AnatomyOfAWinningInvoice.pdf) | annotated_example | 1 | 4/19 | 1/3 | 9.51 |
| [invoice-simplyedit](https://simplyeditpdf.com/assets/examples/sample-invoice.pdf) | standalone | 1 | 8/21 | 0/4 | 3.70 |
| [logistics-lta-bill](https://onemotoring.lta.gov.sg/content/dam/onemotoring/Selling%20%26%20Deregistering/pdf/SampleBL%28label%29.pdf) | annotated_example | 1 | 0/7 | 0/0 | 7.41 |
| [logistics-yjit-bill](https://www.yjit.co.kr/Files/BL_SAMPLE.pdf) | standalone | 1 | 0/8 | 0/0 | 9.84 |
| [logistics-ovrseas-bill](https://ovrseas.io/samples/bill-of-lading-sample.pdf) | standalone | 1 | 0/24 | 0/3 | 0.30 |
| [logistics-exportdoc-packing](https://exportdocpro.com/samples/exportdoc-packing-list-sample.pdf) | standalone | 1 | 7/14 | 0/1 | 6.36 |
| [logistics-packlistly-packing](https://packlistly.com/samples/packing-list.pdf?lang=en) | standalone | 1 | 0/38 | 0/4 | 0.31 |
| [logistics-packlistly-vgm](https://packlistly.com/samples/vgm.pdf?lang=en) | standalone | 1 | 0/8 | 0/0 | 0.28 |
| [logistics-onsemi-packing](https://www.onsemi.com/site/pdf/Packaging-Labeling-Guidelines-Truesense.pdf) | packet_stress | 14 | 0/8 | 0/0 | 52.97 |
| [logistics-fedex-commercial](https://www.fedex.com/content/dam/fedex/us-united-states/shipping/upload/FedEx_International_Pres_General.pdf) | packet_stress | 18 | 0/8 | 0/0 | 44.18 |
| [logistics-ovrseas-packing](https://ovrseas.io/samples/packing-list-sample.pdf) | standalone | 1 | 0/24 | 0/3 | 0.32 |
