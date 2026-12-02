# Independent logistics label audit

Eight of nine cases are visually verified without correction. The sole unresolved requested fact is LTA `/notify_party`: the SAMPLE watermark hides trailing letters, preventing complete independent verification of its exact transcription. The other seven LTA facts are supported.

[Structured findings](../../bench/audits/logistics.json) records that uncertainty. The original [case manifest](../../bench/cases/logistics.json) was not edited. No application extraction or model output was inspected.

**Correction to the initial audit:** the 16 reported encoding findings are retracted. The source JSON correctly contains en dashes (U+2013), multiplication signs (U+00D7), and superscript threes (U+00B3). A diagnostic Python read omitted its encoding argument on Windows, and PowerShell also displayed mojibake. Explicit UTF-8 parsing with `ascii()` verified that all 16 old/proposed pairs were identical. Packlistly truth/evidence and both ovrseas schema labels need no changes. The structured audit retains this correction history.

For LTA, remove the unresolved requested field and its truth/evidence before claiming the entire case is independently verified, or explicitly retain an unresolved status. The finding's proposed null signals no supported replacement; it is not a proposed null business value.

All nine cases were inspected. All 11 requested rows across four arrays were checked against page images: ovrseas bill (3), ExportDoc (1), Packlistly packing (4), ovrseas packing (3). Package quantities remain distinct from product quantities, and net/gross columns match their printed headings. No summary row was incorrectly included and no populated detail row omitted. Descriptions, dimensions, carton ranges, counts and weights are supported as currently stored.

YJIT, ovrseas bill, ExportDoc, Packlistly packing, Packlistly VGM, ON Semiconductor, FedEx and ovrseas packing require no corrections. VGM's declaration date is correctly distinguished from the header invoice date, and container tare is distinct from verified gross mass. ON Semiconductor quantity is 120,000 units, with 2 parcels and 5.2 kg; these are separate printed roles. FedEx's shipper company is correctly distinguished from its contact person.

Independent 216-DPI renders of LTA, YJIT, ON Semiconductor page 7 and FedEx page 7 are retained as ignored local `audit-*.png` files beside the originals. Other cases were checked against existing full-page renders and original PDF metadata; Packlistly typography was additionally checked through pdfplumber. All source hashes and page counts matched the manifest. Evidence is on physical PDF page 1 except the two instructional packet samples, correctly on physical PDF page 7.

Instructional packet pages outside the scoped sample are not additional transactions or a claim of full packet annotation. This review verifies labels before extraction, not pipeline accuracy or production suitability.
