# Qualitative analysis of the seven complex originals

All seven completed outcomes are `needs_review`, with `payload: null`; none has an exact candidate payload. No wrong candidate was published as accepted JSON in this subset. The dominant observed problems are field association and wrapped-row handling, with additional OCR substitutions and lost symbols. Successful evidence-span checks do not establish that a value was read correctly or attached to the right business field.

This analysis compares labels frozen in commit `89a6552` ([complex.json](../../bench/cases/complex.json)) with the seven saved raw outcomes under `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/`. It uses the corresponding entries in [public-baseline.json](../benchmarks/public-baseline.json), whose overall run was still in progress during the first review and is now complete. Original page renders were inspected during independent annotation; the Parseur page was revisited during this analysis. Production code and frozen labels were read but not changed. No new extraction run or tuning was performed.

## Observed outcomes

| Case | Recognition route | Candidate result | Main observed barrier |
|---|---|---|---|
| FileDone scan | RapidOCR, 1 page | No scalar fields; empty items array versus 6 true rows | Requested values often visible in recognized text, but labels lack the required separator; table header split across two recognized lines |
| Parseur stamped | RapidOCR, 2 pages | No header scalars; 20 candidate rows versus 18 true rows; no exact ordered row | Delivery-note continuation lines become separate records; column association absorbs first quantity into description; cap stops further row processing |
| GVSU import | Native pdfplumber, 1 page | Empty object | Multi-column text merges unrelated blocks, and table-based scalar values do not appear as same-line labeled values |
| Pitney Bowes bilingual | RapidOCR, 1 physical page | Empty object | Bilingual labels and side-by-side coupon headings fail literal label/line association despite readable amounts and identifiers |
| German duplicate | RapidOCR, 1 page | Empty object | Three-column party/header layout merges labels and values; duplicated panels do not fix association |
| KChain trade | Native pdfplumber, 1 page | Four header scalars; 2 candidate rows versus 1 true row | Below-label values unresolved; wrapped item description split into a second record |
| EPA actual redacted packet | RapidOCR, 46 pages | Empty object; completed in 142.325 wall seconds | Mixed packet, OCR substitutions, same-line field collisions, below-label date, and checked-category semantics |

The evaluator records 20 matching paths out of 206 annotated scalar values, but this is not an estimate of OCR accuracy or production extraction accuracy. Parseur contributes 11 matches, six of which are coincidental equal values at shifted row positions. Its repeated article numbers and units make that distinction important. KChain contributes nine matches. No complete merchandise table was recovered in the three cases with annotated tables.

## Recognition errors versus association failures

### FileDone: useful text survives, but fields and table structure do not

The recognized page contains the expected invoice identifier and issue date. Their absence from the candidate is therefore not evidence that OCR failed to see them. The extractor requires a label at the beginning of a recognized line, followed by `:` or `#` and a same-line value. This source instead places labels such as `Invoice no.` and `Invoice date` next to values without those delimiters; merged left-side company text also precedes some labels.

There are independent recognition defects: the rupee symbols disappear from the amounts, and the due date becomes `180ctober2026` rather than the printed date with the month name. Those differences would matter if the values reached the string candidate. They are not numeric-normalization failures: the gold schema deliberately preserves currency-bearing amounts as strings.

The full table header is split into `# Description` and `Qty Unit price Amount` on separate recognized lines. The implementation looks for all requested columns on a single line, so it emits `unresolved_table` and `table_coverage`. The empty candidate array is not evidence of a document with no items.

### GVSU: an association failure without OCR

Native text includes the requested invoice number, date, job, shipping mode, delivery date, payment terms, and total. Nevertheless every requested field is unresolved. For example, `/invoice_date` occurs on the recognized line `Germany DATE: JUNE 12, 2023`, so the line does not start with the requested label. The shipping values are in a table below headings, not scalar label-value lines. The total has no required delimiter.

This case establishes that better OCR alone cannot resolve the observed failure class. No item table was requested because an instructional arrow obscures part of an identifier in the source image. Native text's apparent recovery of that hidden identifier was correctly not used to revise gold.

### Pitney Bowes and the German duplicate: readable identifiers inside incompatible layouts

Pitney Bowes' OCR page preserves the account number, rental invoice number, requested charges, tax, total, and due date. However, OCR changes a French accented label, the rental heading does not have the extractor's required separator after its full title, and the charge labels have no separator. The coupon places several bilingual headings on a line with their values on the following line; `/due_date` receives `inline_fields` issues. All six fields remain unresolved.

The German invoice's requested identifier and dates also survive recognition. The identifier sits between the seller and buyer names on one merged line. The invoice date appears below its heading; the due-date line begins with the seller's address. The seller heading shares a line with another labeled block and receives `inline_fields`. European totals survive in recognized text, but they never reach a candidate field. Because those totals and dates were requested as strings, this run does not demonstrate a decimal-comma or date-normalization rejection. It demonstrates an earlier association failure.

This German PDF has native text, but its embedded images trigger the spike's whole-page OCR routing. Its two identical invoice panels are not separate source documents. Nothing in this output demonstrates correct deduplication.

## Table errors can retain valid evidence

### Parseur: physical lines are mistaken for business rows

All seven scalar fields are unresolved even though their values appear in the recognized pages. The larger problem is the item table. Each merchandise row has a description followed by a delivery-note subline. The candidate alternates a merchandise record with a description-only delivery-note record. It reaches the schema's `maxItems: 20` after processing the first ten actual merchandise rows and their sublines, then emits `too_many_rows`. The remaining merchandise rows, including the page-2 item, do not reach the candidate. This is a row-segmentation and completeness failure, not an actual 20-item invoice.

Concrete examples:

- `/items/0/quantity` is absent, while `/items/0/description` ends with `10,400`. The number is recognized but falls into the description bucket. The raw evidence box spans across that column boundary. Given the implementation's approximate word positions within OCR regions, the saved result supports a geometry/association diagnosis; the record does not expose enough raw OCR boxes to isolate the precise upstream segmentation cause.
- `/items/1/description` contains only a delivery-note subline from the first physical row. This text exists in the document, but it is not the description of the second merchandise record.
- `/items/2/amount` is `4006.52`, backed by a valid span containing `4,006.52`. That amount belongs to printed position `020`, the second physical item. Gold's third item, position `030`, has amount `376.96`. The source evidence is valid while the JSON row association is wrong.
- `/items/16/position` is `060`, with recorded OCR score about `0.9985`. The corresponding printed physical position is `090`; it has also been moved to candidate index 16 by inserted continuation records. This combines a confident digit-recognition error with wrong row placement. Gold at index 16 is position `170`.

The evaluator's 11 matching Parseur paths comprise five values in the first physical row and six equal-by-coincidence values after the row shift. For example, candidate `/items/8/article_number` equals gold because both physical rows use the same article number, although the candidate row comes from printed position `050` and gold index 8 is position `090`. Equal repeated values must not be described as successful row association. No ordered row matches completely.

The original source also contains a separate printed identifier conflict: the labeled header says `LP-2026-3012`, while the large page-1 heading says `LP-2026-3042`. Gold explicitly requests the labeled header. OCR renders the large heading as `LP-2026-3012`, obscuring that disagreement in canonical text. No invoice-number candidate is returned, and no `ambiguous` issue is emitted. This run therefore does not prove detection of the source conflict.

### KChain: native text shows the same wrapped-row problem

The four inline scalar fields that succeed are the invoice number, invoice date, letter-of-credit reference, and currency. Seller, buyer, and final total remain unresolved because the values sit below their labels.

The first candidate item's description stops after `150cm width,`; the continuation becomes a second object containing only a description. Gold contains one merchandise record whose description joins both printed lines. Five other first-row cells match, but the merchandise row is incomplete. `unresolved_cell`, `table_boundary`, and schema validation issues prevent publication. Since this result uses native text, this wrapped-row failure is independent of OCR quality.

Both Parseur and KChain pass the recorded evidence-integrity checks for their returned scalar spans. They still contain wrong or incomplete business records. Span integrity tests whether candidate evidence refers to recognized text; it does not establish image transcription accuracy, role assignment, row completeness, or business correctness.

## Actual redacted packet: completed, but no usable extraction

The EPA packet completed rather than timing out: 142.016 pipeline seconds and 142.325 wall seconds for 46 OCR pages. There are 41 `low_ocr_score` page issues plus the unconditional OCR-review issue. The four selected visible business facts all remain unresolved.

On physical page 2, OCR reads the service date without spaces on the line below its label. It reads City Chicago on a line that also contains state, zip, and phone labels, triggering `inline_fields`. The state's recognized spelling is `llinos`, not the printed Illinois. The checked category appears as `XCommercial`; the schema asks for a Boolean, but the baseline supports literal true/false or yes/no, not checkbox interpretation. This value never reaches normalization, so the actual emitted issue is `unresolved`, not `invalid_value`.

No redacted identifier, amount, or party name was requested or reconstructed. The blank candidate does not establish absence of those facts; the case deliberately tests only visible, nonpersonal facts. Most of the 46 pages are unrelated correspondence or repeated attachments. The measured runtime belongs to that entire unchanged packet and cannot be treated as per-invoice throughput.

## Limits of the conclusion

The conservative publication gates worked for these seven specific outputs: all require review and no accepted payload was produced. That does not calibrate confidence or establish a false-acceptance rate on unseen documents. The evidence demonstrates specific recognition, association, and row-segmentation failures; it does not isolate the effect of every image defect or justify aggregate accuracy claims from a convenience sample.

No `invalid_value` issue appears in these seven outcomes. Most locale/currency/date challenges were deliberately requested as strings, and many fields failed earlier during association. Normalization should therefore not be blamed for missing German totals, nor credited with handling them. The observed distinction is that readable source text, valid spans, and schema-compatible partial values can coexist with unusable business extraction.
