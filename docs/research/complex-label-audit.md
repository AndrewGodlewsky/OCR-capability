# Independent complex-document label audit

The `benchmark_logistics` agent independently reviewed all seven final cases in `bench/cases/complex.json`: **206 requested values and all 25 annotated merchandise rows match their source renders. No transcription correction is proposed.** `bench/audits/complex.json` pins the reviewed manifest hash and records two source ambiguities that must remain visible in reporting.

Parseur's top-right `Invoice no.` is **LP-2026-3012**, repeated on page 2; the large page-1 heading says **LP-2026-3042**. The current schema explicitly selects the top-right field, so its label is correct for that location. This does not resolve the contradictory document-level business identifier. An unrestricted request for the invoice number would have ambiguous gold and should require review.

Parseur's raster micrometre glyph also cannot establish whether the original character was U+00B5 MICRO SIGN or U+03BC GREEK SMALL LETTER MU. The conventional U+00B5 transcription is reasonable, but scoring must treat the compatibility-equivalent glyphs alike. Byte-exact character identity is unverified.

| Case | Checked scope |
| --- | --- |
| Filedone | Six scalar header/summary facts and all six five-column rows. Rupee symbols visibly printed and correctly stored as U+20B9. |
| Parseur | Seven scalar facts and all eighteen seven-column rows: seventeen on page 1, one on page 2. Duplicate articles remain distinct; delivery-note sublines included; carry-forward summary excluded. Printed final EUR 45,078.62 retained and agrees with the listed amounts. |
| GVSU | Seven requested scalar facts. Printed final total $11,996.32 retained; malformed grouping in an unrequested line total is not repaired. |
| Pitney Bowes | Six facts from upper embedded panel; all evidence correctly names physical PDF page 1 despite embedded invoice-page labels. |
| German duplicate | Seven scalar facts in repeated panels; seller/buyer roles, dates and European amount strings match. |
| KChain | Seven scalar facts plus all six columns of its one merchandise row. Printed USD total retained; wrapped description complete. |
| EPA | Four visible facts on physical PDF page 2 only. Service date, city, state and the marked Commercial category match. No redacted information inferred. |

Eight selected physical pages were visually inspected, with larger existing renders for small text. Original PDF hashes, evidence coverage and page assignments were independently checked. The 46-page EPA packet was not comprehensively audited beyond its four requested page-2 facts. No extraction/model/OCR output was consulted and the case manifest was not modified. This is transcription verification under the selected schemas, not validation of the underlying transactions or a measurement of extraction accuracy.
