# Independent invoice label audit

The `benchmark_logistics` agent independently checked all eight cases in `bench/cases/invoices.json` against the downloaded original PDF renders before extraction. **No corrections were found.** The machine-readable review is `bench/audits/invoices.json`; it records the manifest hash reviewed, case coverage and limitations. The case manifest was not modified.

The review covered all 141 requested scalar facts, including every cell in 22 annotated item rows, across ten pages. Original PDF hashes, evidence-page assignments, complete row order, field roles, date strings, currency marks and Unicode transcription were checked. Raw PDF text was supplemental; visual source pages governed the review. No application pipeline, model or OCR output was used.

| Case | Visually checked scope |
| --- | --- |
| Sliced | Six header/summary facts and one complete five-column service row. Wrapped description and dollar symbols match. |
| Belgian e-invoice | Eight scalar facts across pages 1 and 2; seller VAT/email distinguished from buyer details. Page 3 verified blank. No item array requested. |
| TCPDF | Six scalar facts and both six-column rows; leading-zero positions, German spelling and currency code preserved. |
| SectionTotal | Six scalar facts and all five five-column billable rows across two sections; section headings/subtotals correctly excluded. |
| NYU | Four scalar facts and all three two-column service rows. Printed `pices` typo retained; accounting-style dollar marks do not alter numeric amounts. |
| ExamplePDF | Seven scalar facts and all four four-column rows, including shipping. Printed USD total preserved. |
| FreshBooks | Seven scalar facts and all three four-column rows within the central invoice; leading zeros checked. Explanatory callouts excluded. |
| Simply Edit PDF | Five scalar facts and all four four-column rows transcribed from the scanned original. No currency or date interpretation inferred. |

FreshBooks remains an instructional infographic, not an ordinary standalone invoice. Sliced's paid watermark and generic payment terms are not used to override the explicitly printed due amount/date. The review confirms source transcription for the selected tasks, not underlying transaction validity, full-document labeling, production representativeness or extraction accuracy.
