# Public logistics PDF acquisition and annotation

Nine populated publisher samples were retrieved on 2026-12-02. Seven are standalone documents and two are educational packets with an embedded sample. They represent seven publishers. No blank form is included as a positive case. The source originals remain under ignored `artifacts/public-pdfs/logistics/`; `bench/cases/logistics.json` contains source URLs, SHA-256 hashes, supported schemas, expected payloads and evidence for every requested scalar.

All annotations were written from the source before running or inspecting the application extraction pipeline. Local `pdfplumber` text was used for transcription assistance and each selected page was rendered with PDFium in a separate command-line Python process and visually inspected. Raster-only fields were read from the render. This is one agent's visual annotation, not an independently double-reviewed gold set. Wrapped cell text is transcribed with spaces; punctuation, units, identifiers and printed date strings are retained. Numeric table values normalize only thousands separators and decimal representation, with literal printed formatting retained in evidence quotes. Blank cells and summary rows are not invented as line items.

## Included sources

| Case suffix | Publisher and source | Scope and features |
| --- | --- | --- |
| `lta-bill` | [Singapore Land Transport Authority sample B/L](https://onemotoring.lta.gov.sg/content/dam/onemotoring/Selling%20%26%20Deregistering/pdf/SampleBL%28label%29.pdf) | One-page vehicle shipment sample; scanned form, watermark, instructional callouts, multiple parties. Eight scalars. |
| `yjit-bill` | [YJIT sample B/L](https://www.yjit.co.kr/Files/BL_SAMPLE.pdf) | One-page raster test bill; large watermark and boxed fields. Eight legible scalars; obscured cargo cells are not asserted. |
| `ovrseas-bill` | [Publisher template/sample page](https://ovrseas.io/templates/bill-of-lading) | One page, six scalars and all three cargo rows across all six physical columns. Separate container table is outside the cargo-array scope. |
| `exportdoc-packing` | [ExportDoc Pro packing-list sample page](https://exportdocpro.com/en/documents/packing-list) | One-page image-based demo; six scalars and its complete one-row, eight-column table. The landing-page illustrative data differs from the downloaded PDF; PDF pixels govern truth. |
| `packlistly-packing` | [Packlistly fictional samples](https://packlistly.com/samples?lang=en) | One page, six scalars and complete four-row, eight-column table, wrapped SKU/description cells, en dashes, multiplication signs, pieces and pairs. |
| `packlistly-vgm` | [Packlistly fictional samples](https://packlistly.com/samples?lang=en) | One-page mass declaration, eight scalars. Header invoice date and declaration date differ. Related sample shipment to the packing list. |
| `onsemi-packing` | [ON Semiconductor packaging and labeling guide](https://www.onsemi.com/site/pdf/Packaging-Labeling-Guidelines-Truesense.pdf) | **14-page educational packet**, eight scalars from PDF page 7 only. Barcode-rich pictured packing list with publisher-redacted customer identities. Page 14 contains another sample. |
| `fedex-commercial` | [FedEx international shipping presentation](https://www.fedex.com/content/dam/fedex/us-united-states/shipping/upload/FedEx_International_Pres_General.pdf) | **18-page educational packet**, eight scalars from PDF page 7 only. Pictured commercial invoice beside presentation text; other pages contain instructions and other documents. |
| `ovrseas-packing` | [Publisher packing-list sample page](https://ovrseas.io/templates/packing-list) | One page, six scalars and complete three-row, six-column table. Two blank rows and summary total are excluded. |

Four complete tables contain eleven populated detail rows in total. Array scopes include every physical column of their requested table. Every selected document's truth describes only its requested schema fields, not every printed fact in the document.

## Cohort and rights limits

- Separate the two `embedded_sample` / `instructional_packet` cases from standalone-document performance. They are intentionally retained as packet stress cases, not counted as 32 transaction pages or converted into new fictitious standalone sources. Page-scoped schemas may be difficult for the current whole-document parser; no extraction result informed their labels.
- Group the two ovrseas cases by publisher/layout. Their reference/vessel overlap but parties and cargo quantities differ in the publisher PDFs; no cross-document consistency is assumed. Similarly group Packlistly's two related fictional shipment documents. Nine files do not mean nine independent suppliers.
- These public samples reflect realistic business layouts, but they are not a random sample of actual transactions. No accuracy calibration or production representativeness is established by acquisition alone.
- Redistribution permission was not established for any source. Public accessibility, download buttons and free use do not establish a right to republish the source PDFs. Every record is `redistribution: not_granted`; `rights_url` points to the inspected publisher/source context, not to an asserted license. Do not commit the PDFs, renders or raw transcription text to Git.
- Browser/UI automation and manual application UI checks were not performed. No hosted inference/OCR service was used. Source retrieval used ordinary public HTTPS downloads.

## Exclusions and acquisition limits

| Source considered | Disposition |
| --- | --- |
| [Rockwell Automation sample packing list](https://www.rockwellautomation.com/content/dam/rockwell-automation/sites/downloads/pdf/samplepackinglist.pdf) | Public search result shows a populated sample, but direct download returned **HTTP 403** on 2026-12-02. Not included and no access-control workaround attempted. Its merged carton/weight cells would need careful labeling if later accessible. |
| [HKTDC sample packing list](https://www.hktdc.com/resources/MI_Portal/Article/sbr/2009/04/247200/1439794920861_SampleofPackingListen.pdf) | Search-visible document is essentially a blank form with a sample company header; rejected as a positive business-document example. |
| [AAL bill of lading](https://aalshipping.com/wp-content/uploads/2024/09/BL.pdf) | Search-visible sample is an unpopulated form; rejected as a positive example. |
| [XunL packing-list sample](https://www.xunl.net/tools/en/packing-list-template/) | Publisher says downloads are generated in the browser. No direct existing PDF link found; not generated locally or through browser automation and not included. |
| [PennDOT publication 221](https://www.pa.gov/content/dam/copapwp-pagov/en/penndot/documents/public/pubsforms/publications/pub%20221.pdf) | Search locates a sample on page 123, beyond the API's 50-page input limit for the intact original. Not included or silently cropped. |
| [UN report S/2021/229](https://digitallibrary.un.org/record/3905159/files/S_2021_229-EN.pdf) | Search excerpt showed a 548-page report and a bill labeled “Source: Confidential.” Excluded; public research/demo samples are preferable here. |

No unreachable or ambiguous source was silently converted into synthetic data. The manifest's hashes refer to byte-for-byte downloaded PDFs. Renders and raw text are annotation aids only.
