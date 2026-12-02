# Invoice failure analysis

The eight invoice cases recovered 50 of 141 requested fields, with one complete item table and no complete document candidate. All eight required review. Across the full 24-original cohort, all 24 required review: 15 of 17 returned scalar values were exact, but only 15 of 156 requested scalars were recovered. The two incorrect returned scalars both came from the Simply Edit PDF invoice. These results show limited coverage and residual transcription errors; zero false acceptances here accompanies zero automatic acceptances. [Original results](../benchmarks/public-baseline.json)

The analysis uses frozen source truth and retained final results. It changes neither extraction code nor labels. The [frozen catalogue](../../bench/frozen.json) identifies original source bytes and annotations; controlled variants are related views of the same sources, not additional independent invoices.

| ExamplePDF input | Engine | Exact fields / requested | Complete ordered item rows | Missing requested fields | Outcome |
|---|---|---:|---:|---:|---|
| Original native PDF | pdfplumber | 19 / 23 | 4 / 4 | 4 | needs_review |
| Rasterized at 216 DPI | RapidOCR | 3 / 23 | 0 / 4 | 20 | needs_review |
| 150 DPI grayscale with blur | RapidOCR | 3 / 23 | 0 / 4 | 20 | needs_review |
| Rasterized and rotated 90 degrees | RapidOCR | 2 / 23 | 0 / 4 | 19 | needs_review |

The native ExamplePDF case recovered all 16 item cells, including the shipping row, plus subtotal, tax and total due. Its invoice number, invoice date, due date and terms remained unresolved. The canonical text puts date, due date and terms on one line; the result explicitly flags `inline_fields`. It also flags a conservative `table_boundary` issue even though its four returned rows match the full gold table. A complete table therefore did not become an accepted document. [Original results](../benchmarks/public-baseline.json)

After rasterization, the same subtotal, tax and total due remain correct. The four items are still largely visible in the recognized text, but the `Description Qty Unit Price Amount` header is absent. The original's very pale table header was already recorded as a source feature before extraction. The observed loss of this header, together with `unresolved_table` and `table_coverage`, supports a header-recognition failure rather than a claim that all item content vanished. Both unrotated variants return `items: []`; this is an unresolved candidate, not verified evidence that the invoice has no items. The scorer records the empty-array placeholder separately as an extra structural leaf. [Controlled-variant results](../benchmarks/variants-baseline.json)

The rotated variant further disrupts reading order. Its invoice-date candidate is `2026-07-15 INVOICE`, and its total-due candidate is `Tax (8.25%): 15.00 6.75 0.85 4.20`. Only due date and terms match. Those two variant errors are separate from the two errors in the original cohort; they must not be combined when reporting the originals' 15/17 scalar precision. The source's correct amount remains visible elsewhere in recognized text, showing that finding text and assigning its business role are distinct problems.

The two incorrect original scalar values are:

| Case and path | Frozen source truth | Returned candidate | Observed difference |
|---|---|---|---|
| `invoice-simplyedit` `/bill_to` | `Greenleaf Stationers, Pune` | `GreenleafStationers,Pune` | Spaces lost in the recipient name and after the comma. |
| `invoice-simplyedit` `/amount_in_words` | `Six thousand three hundred fifteen only.` | `Sixthousand three hundred fifteen only.` | Space lost between the first two words. |

Both strings are faithful copies of the pipeline's recognized text, but are not exact transcriptions of the visually verified source. Their recorded OCR scores are approximately 0.974 and 0.961. Evidence-offset checks pass because the snippets occur at the reported positions in that recognized text. This establishes internal traceability, not correctness against the original page; the scores are not calibrated probabilities of factual correctness. The frozen exact-match rule preserves internal spaces and was not relaxed after observing these errors. The result remains `needs_review`, with no accepted payload. [Original results](../benchmarks/public-baseline.json)

Other invoice failures expose different layout limits:

- **SectionTotal:** the candidate treats the section heading `Hardware and installation` as an item, shifts the next three products by one row, then stops at the first subtotal. It omits both monthly-support products. Several copied values are correct in isolation but belong to the wrong ordered row; positional scoring correctly penalizes that misalignment. The candidate contains four rows for five actual billable items.
- **Sliced Invoices:** one wrapped service becomes two candidate rows. `WebDesign` and `Thisisasampledescription...` split a single full service description and lose spaces. The numeric/rate cells match, but the complete item does not.
- **NYU:** the text layer separates digits within amounts, including `4 62.00`, `3 5.50` and `7 0.00`. Numeric parsing rejects these rather than silently repairing them. Returned description cells contain only trailing fragments such as `(71 pieces x $.50)`; three returned rows do not equal three complete correct rows.
- **Belgian invoice:** three scalars resolve, while stacked metadata and the seller email do not. Its genuinely blank third page is reported as unreadable and invokes OCR/review handling. This is a source-layout/coverage limitation, not evidence of a missing transaction page.

These are observations from this small public-sample cohort, including an annotated infographic and controlled raster variants. They do not estimate production accuracy. The results support keeping review gates while improving recognition and layout association in later work; no fixes or source-specific exceptions were introduced during this analysis.

Local diagnostic evidence remains under ignored paths, including `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/invoice-simplyedit.json`, `artifacts/benchmark/results/8c449941f4054fd38895c734d095346b/invoice-examplepdf.json`, and `artifacts/benchmark/results/cef1c8f2e2004d0ca0409ee8c8856545/invoice-examplepdf--scan216.json`. These are local audit references, not links expected to work in a fresh checkout. The published summaries retain case-level scores and issue counts; original URLs, hashes and independently reviewed truth are in the frozen catalogue.
