# Logistics baseline failure analysis

The completed baseline returned **`needs_review` for all nine logistics originals**, with no accepted payload and no exact candidate. Only **7 of 139 requested values** matched the frozen labels at their expected paths: two scalar fields and five table cells, all from ExportDoc Pro. None of the eleven requested merchandise rows was complete and correct in order. These are results for this small, deliberately difficult sample set, not a calibrated accuracy estimate.

The principal limitation is **association of readable text with document structure**, not simply inability to read PDF characters. Four native-text documents produced zero correct values even though their identifiers, parties and measurements appear in recognized text. OCR adds genuine character, spacing and localization errors, but it also reads many of the values that the field matcher leaves unresolved.

This analysis uses the frozen, independently reviewed labels and the completed [baseline report](../benchmarks/public-baseline.json), run directory `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/`. It does not change code, schemas or truth. Raw results contain recognized page text, candidates, evidence and issue records; paths below refer to local ignored artifacts and are not included in GitHub.

## Measured outcomes

| Original case | Recognition used | Correct values | Candidate table rows / expected | Wall time | Raw result |
| --- | --- | ---: | ---: | ---: | --- |
| LTA B/L | OCR, 1 page | 0 / 7 | Not requested | 7.4 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-lta-bill.json` |
| YJIT B/L | OCR, 1 page | 0 / 8 | Not requested | 9.8 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-yjit-bill.json` |
| ovrseas B/L | Native, 1 page | 0 / 24 | 0 / 3 | 0.3 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-ovrseas-bill.json` |
| ExportDoc packing list | OCR, 1 page | 7 / 14 | 2 / 1 | 6.4 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-exportdoc-packing.json` |
| Packlistly packing list | Native, 1 page | 0 / 38 | 12 / 4 | 0.3 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-packlistly-packing.json` |
| Packlistly VGM | Native, 1 page | 0 / 8 | Not requested | 0.3 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-packlistly-vgm.json` |
| ON Semiconductor guide | OCR, 14 pages | 0 / 8 | Not requested | 53.0 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-onsemi-packing.json` |
| FedEx presentation | OCR, 17 pages; native, 1 page | 0 / 8 | Not requested | 44.2 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-fedex-commercial.json` |
| ovrseas packing list | Native, 1 page | 0 / 24 | 0 / 3 | 0.3 s | `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/logistics-ovrseas-packing.json` |

The two guides are packet stress cases with requested facts on physical page 7, not 32 transaction pages. LTA is an annotated sample. Repeated publisher/layout families are correlated. The summary above covers original PDFs only.

## Readable values do not become labeled fields

The [scalar matcher](../../spikes/baseline/src/docjson/extraction.py) requires a recognized line to begin with a known label followed by `:` or `#` and its value. It does not associate a box label with the line below it, or understand a multi-column row of labels above a row of values. Schema descriptions describe these roles for the benchmark but do not drive this baseline's matching.

The native ovrseas packing list illustrates the gap clearly. Recognized text preserves `Invoice Number Invoice Date Reference Buyer Reference`, followed by `INV-2025-001234 11 Jan 2025 SHP-2025-0042 PO-78542`. Both party names also survive. Nevertheless all six scalar fields are unresolved. This is a field-association limitation on native text, not an OCR failure.

Likewise Packlistly VGM preserves `Booking number Method`, then `FICTIONAL-BOOKING-024 Method 2`; it preserves `Verified gross mass` followed by `2,709.3 kg`. All eight requested scalar fields remain missing. The declaration date `2026-10-15` is intact near the top even though a second signature-area occurrence is interleaved with watermark characters. Thus that damaged second occurrence alone does not explain the absence of the field.

ON Semiconductor adds an explicit conservative gate. Page 7 is recognized as `(2V) VENDOR ID:689606 (11K)PACKINGLIST:BBET2M DATE:13 AUG14`. The correct vendor ID and packing-list number are present, but the line contains multiple labeled fields. `/vendor_id` gets `inline_fields`; the subsequent labels are not at the line start. The manufacturer part number is also visibly present in recognized text, but its line ends with another label and is rejected as `inline_fields`. Other fields have OCR punctuation differences or values displaced above/beside their labels. The empty candidate therefore combines layout rejection with some recognition degradation.

## Native tables fail on headers, wrapping and watermarks

Both ovrseas tables have complete readable data but multi-line column headers. For example the packing-list header is recognized as `DESCRIPTION QTY KIND & NO OF NET WT GROSS WT MEAS. (M³)`, then `PKGS (KG) (KG)`. The current table matcher requires all complete requested column labels on one recognized line. It finds no complete header, emits `unresolved_table` and `table_coverage`, and returns `items: []`. All three source rows remain legible in recognized text. An empty returned array is not verified absence of merchandise.

Packlistly gets past header detection but fails to construct logical rows. Its diagonal watermark is native text: letters such as `E`, `P` and `M` appear as separate recognized lines inside the table. The candidate starts with `{"description":"E"}`. The first real product is shifted to candidate row 1, with description `TP-45 L`; its wrapped product name becomes a later record. Four actual rows expand to twelve candidate records. Gross-weight fields fail numeric parsing, size fields are missing, and the footer's carton count `36` becomes the last candidate's `size`.

This behavior matches the baseline's line-by-line row construction and header-position column assignment. It does not merge a SKU line with its continuation, filter rotated watermark letters, or reliably distinguish an unlabeled footer boundary. The observed numeric parsing failures also show that readable tokens alone do not establish correct column membership.

The zero correct-path score for Packlistly should not be interpreted as zero readable information. Candidate row 1 contains the correct first product's carton range `1–10`, carton count `10`, per-carton count `12`, quantity `120 pcs` and net weight `180.0`. Later rows preserve comparable measurements. These values are displaced and incomplete, so they cannot count as correct ordered item records or safely populate the expected payload.

## OCR has both successful fields and real reading errors

ExportDoc is the clearest partial success. OCR produces same-line `DocumentNo.:PL-20260830-08300186` and `Date:2026-08-30`; both become correct scalar candidates. The item SKU `CT-2408`, package count `20`, net weight `150`, gross weight `170` and volume `1.680` are also correct. These seven values have evidence, but the candidate is incomplete.

The source row number `1` is absent from recognized text. `500 PCS` becomes `500PCS`, creating an exact-string mismatch. The first description line is recognized as `100% Cotton T-shirt,unisex,`, and its continuation as `assortedcolors`. The candidate description loses `100%` and the continuation, while the continuation generates a second empty row. Thus the row has both recognition loss and layout/column-association failure. Seller and buyer spacing is degraded, while incoterm and destination values remain readable; all four scalar roles are unresolved because their layout does not fit the scalar grammar.

YJIT OCR preserves `TEST20230328001`, `SHANGHAI, CHINA`, `11.000CBM`, `THREE(3)` and `MAR.28.2023`. It also introduces fullwidth commas, dropped spaces and severe small-print errors. The requested bill identifier is beside a separate label and mixed into the shipper's recognized line; all requested fields remain unresolved. LTA similarly preserves both company names, `Yellowstone, UK`, the on-board date and gross weight, while damaging labels and combining original content with instructional callouts. Neither result supports the claim that OCR read nothing; neither supports automatic acceptance.

FedEx page 7 retains the air-waybill identifier, export date, export reference, destination and total numerals, but loses spaces in names and countries and separates multi-line labels from values. The candidate is empty. Processing the entire presentation adds cost and unrelated page-level OCR warnings without solving the association problem on the requested invoice.

## What the review status and evidence prove

All nine runs completed without a reported execution error. Their conservative gates prevented publication of the observed incomplete and malformed candidates. That is useful behavior, but zero false acceptances when nothing is accepted is not evidence of useful automatic coverage or general safety.

The report's evidence checks found no missing/invalid span references for returned grounded values. Those checks concern correspondence to recognized text, not source truth or business-role correctness: Packlistly's watermark letter `E` has a valid native-text evidence span and is still not a product description. OCR confidence also cannot establish correct row/column association.

These outcomes support prioritizing spatial field association, multi-line header reconstruction, wrapped-row grouping, watermark separation and table/footer boundaries before interpreting model suggestions as accepted payloads. They do not establish that replacing native extraction with OCR, adding label aliases, or increasing OCR confidence thresholds would solve those structural failures. Such changes require separate experiments against the frozen labels, with accepted and review outcomes reported independently.
