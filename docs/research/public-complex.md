# Public complex PDF annotation set

Annotated on 2026-12-02 UTC. Seven unchanged public PDFs, 206 scalar truth values, and three completely annotated merchandise tables (6, 18, and 1 rows). Six PDFs are publisher samples; one is an actual redacted regulatory packet. They must be reported as separate cohorts.

The machine-readable manifest is [complex.json](../../bench/cases/complex.json). Downloaded originals, rendering PNGs, and the raw PDF inventory live in ignored `artifacts/public-pdfs/complex/`. None of those binaries should be committed. SHA-256 values in the manifest bind truth to the downloaded bytes.

## Source inventory

| Case | Publisher and source | Physical pages | Intrinsic challenge | Annotation scope |
|---|---|---:|---|---|
| complex-filedone-scan | [filedone.ai specimen](https://filedone.ai/sample-files/sample-scanned-invoice) | 1 | Raster only, skew, grain, dust, rupee amounts | Six header/summary fields and all six item rows |
| complex-parseur-stamped | [Parseur specimen](https://parseur.com/blog/sample-pdf-invoice) | 2 | Raster only, stamps and handwriting, repeated article numbers, wrapped descriptions, four-decimal unit prices, carry-forward summary | Seven scalar fields and all 18 item rows |
| complex-gvsu-import | [GVSU commercial-invoice teaching sample](https://www.gvsu.edu/cms4/asset/E3BF6FFC-E2F3-2185-38E8722D44B1DC58/3_sample_commercial_invoice%282%29.pdf) | 1 | Callout arrows over data, multiple party blocks, two tables, wrapped headers, US-style dates | Seven visible business fields; obscured item table excluded |
| complex-pitney-bilingual | [Pitney Bowes support sheet](https://www.pitneybowes.com/content/dam/support/general/en_CA_Support_Images/pb_inc_sample.pdf) | 1 | Two raster invoice panels within one physical PDF page, bilingual labels, small text, coupon, repeated totals | Six fields in upper invoice panel |
| complex-german-duplicate | [Online-billing-service invoice examples](https://online-billing-service.com/online-invoices-samples) | 1 | Same invoice printed twice, German/English labels, comma decimals, dot thousands separators, nine table columns | Seven scalar fields; no row deduplication implied |
| complex-kchain-trade | [KChain trade-finance sample](https://kchain.solutions/showcase/templates/template-commercial-invoice.pdf) | 1 | Wrapped product description and stacked narrow payment/total blocks | Seven scalar fields and the complete single-row table |
| complex-epa-redacted | [EPA public redacted filing](https://www.epa.gov/system/files/documents/2025-09/07rr-25-r5-complaint_mfr_redacted.pdf) | 46 | Actual raster-dominated packet, duplicate attachments, handwriting, sideways correspondence, redactions, unrelated records | Four nonpersonal visible facts on the service invoice on physical page 2 |

KChain is medium complexity; the other six are high. These labels describe layout/recognition challenges, not measured extraction success.

## Independent annotation method

1. Locate public PDFs through web research and download directly by HTTP. No account, paywall, browser UI, hosted OCR, or hosted document extraction was used.
2. Inspect PDF structure with pdfplumber (page dimensions, text character counts, image counts, and native text as an annotation aid). Native text was not treated as truth when glyphs or layout were unclear.
3. Render PDFs locally using pypdfium2 in a dedicated Python process and inspect page images. All selected truth values were visually checked. The EPA packet was reviewed through page contact sheets, then its selected invoice page at higher resolution. The Pitney Bowes small header was also enlarged.
4. Transcribe requested values, all columns of selected merchandise tables, and a per-scalar JSON Pointer/page/quote evidence record. No application extraction runs or candidate outputs were viewed before labels were saved. Supplier answer-key downloads were not used. Search snippets and publisher prose were useful for discovery but did not override downloaded pixels.
5. Validate every schema with the spike's `compile_schema`, validate truth with Draft 2020-12 JSON Schema, verify each file hash, and assert a one-to-one match between truth scalar paths and evidence entries. All seven cases passed these metadata checks; these are not OCR/extraction results.

Every schema is closed, uses supported types, and requests a bounded business subset. The three item arrays contain every merchandise row and every physical table column in the selected tables. Summary and carry-forward rows are excluded explicitly. Repeated article numbers remain separate records. Numeric grouping is normalized only for numeric schema fields. Currency-bearing and European-format amounts remain strings. Wrapped description lines are joined with one space, including Parseur delivery-note sublines. Evidence quotes retain printed number formatting.

There has been one visual annotation pass, not independent dual annotation. `single_agent_visual_verified` deliberately records that limit. PDF inspection is not a manual check of the application's UI.

## Findings that must survive evaluation

- **A conflicting source identifier:** Parseur's top-right `Invoice no.` and page-2 heading show `LP-2026-3012`; the large page-1 heading shows `LP-2026-3042`. The schema explicitly targets the labeled header. This conflict must remain visible in review, not be silently corrected. The 18-row table has 17 rows on page 1 and one row on page 2, plus carry-forward summaries that are not items.
- **Changing source bytes:** The German invoice URL generated `SRV-1841`, dated `02.12.2026`, on retrieval. Search-index text showed an older invoice. A later download may change; require the manifest hash to match and stop on drift. Never replace truth automatically to match a newly generated file.
- **Physical versus printed page counts:** Pitney Bowes is one physical PDF page, although its embedded images say page 1 and page 2. Both evidence blocks therefore refer to physical page 1.
- **Obscured and malformed values:** A GVSU annotation arrow covers part of the final item identifier. Its first merchandise line total is visibly printed with malformed grouping (`$1,0268.00`). No item table is requested for that case, and no value was repaired by arithmetic or native-text guesses.
- **Actual public packet:** The EPA file is 19,135,792 bytes and 46 pages. Invoice number, customer identity, parts of addresses, and total are redacted. Only service date, city, state, and the visibly checked Commercial category are requested. An X mark supports the Boolean truth; it is not printed `true`/`yes` text. This packet can legitimately time out or need review under current spike limits. It is not a standalone invoice or an endorsement of the allegations in surrounding correspondence.
- **Raster does not mean real-world scan:** FileDone and Parseur explicitly publish fictional specimens designed to look scanned. These are unchanged publisher originals, but their noise was generated by the publisher. They must not be described as naturally acquired office scans. No additional rotation, degradation, or page splitting was applied to benchmark inputs by this agent.

## Rights and distribution

FileDone expressly dedicates its specimens to [CC0 1.0](https://filedone.ai/sample-files/sample-scanned-invoice); its manifest records `CC0-1.0`. Parseur says its fictional specimen can be shared, but a formal license was not established. The other publishers provide publicly accessible examples or records without an established license for redistribution of these PDFs. Conservatively, all six remaining cases record `redistribution: not_granted` with a source/rights URL for review. Public access is not a redistribution grant; a US government host also does not establish rights to third-party attachments.

Keep all originals and image renders local and ignored. Share source URLs, hashes, requested schemas, and the narrow factual annotations rather than copying the PDFs into Git. No private document or unredacted identity was sought or reconstructed.

## Rejected or limited sources

- The KChain showcase landing URL was unavailable through the research reader; its direct first-party PDF was reachable and visually identified itself as the Trade Finance Showcase sample. The manifest uses the verified direct PDF as its landing reference.
- The FedEx nonradioactive checklist sample and Transport Canada dangerous-goods bulletin mostly provided blank or instructional forms. They were not added as populated extraction positives.
- A Michigan government dangerous-goods example was embedded around page 69 of a larger manual, outside the spike's 50-page admission limit. It was not added or trimmed to manufacture a qualifying source.
- Search results for third-party document-sharing sites were not used because provenance, rights, and download access were weaker than first-party sources.
- GVSU's obscured final item identifier prevented defensible complete-table annotation. The selected scalar scope avoids inventing that value.

## What these samples cannot establish

This is a deliberately difficult convenience sample selected by visible characteristics, not a random production corpus. Six of seven originals are demos or teaching material. All seven happen to be invoice-oriented; complementary packing lists and bills of lading are supplied by the other research sets. The actual filing is one regulatory packet with repeated attachments, not 46 independent invoices. Rights, mutable URLs, source errors, sparse annotation scopes, English-biased OCR, and single-pass annotation remain limitations. Do not claim production accuracy, representative failure rates, calibrated confidence, or successful UI behavior from these annotations.
