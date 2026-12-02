# Final review of working spike at 8dc2762

> Pre-fix review snapshot. Findings below were reproduced and resolved in the subsequent fix pass. See [verification and disposition](verification.md). This report is preserved rather than rewritten to hide failures.

The service reads PDFs on a local CPU, associates printed values with a supplied schema, and returns a payload or a review candidate with evidence. The committed demonstration and management handoff cover the intended spike. Four ordinary native-document cases produce accepted business data with the wrong field or row content.

## Critical findings

1. **A colon in a table cell truncates the accepted table.** At `src/docjson/extraction.py:145`, any colon clears the column anchors and skips further rows until another complete header. I generated a native PDF with an aligned SKU, Description, Quantity table containing A/Apple/1, B/Size: XL/2 and C/Pear/3. The normal pipeline returned `accepted`, only row A and no issues. Check whether a line is an aligned data row before recognizing a footer. Flag ambiguous breaks for review. Require a regression that preserves all three rows or withholds the payload.

2. **Asking for fewer columns corrupts selected string values.** At `src/docjson/extraction.py:129` and `:152`, the table uses only requested column positions and appends all remaining words to the previous requested column. I used the committed native invoice and changed its line-item schema to request only `sku`. It accepted the first SKU as `A-00 Steel bracket type 1 2 15 30`. The correct value is `A-00`. Track all physical header boundaries, or send tables with unaccounted-for headings to review. Test this using the existing invoice fixture.

3. **One printed fact can fill multiple independent business fields.** The independent matching loops at `src/docjson/extraction.py:95`, `:120` and `:182` permit reuse of a single source span. A PDF with one printed `Name: Contoso` and a schema asking for both buyer.name and seller.name with the title Name returned both parties as Contoso, accepted, with exactly the same evidence range. Two requested arrays with the same column names likewise published the same single physical table as both ordered and shipped quantities. At `:185`, only the immediate parent survives recursive qualification, so buyer.address.city and seller.address.city also both accepted one printed Address City. Hold contested source assignments for review, including shared physical tables, and preserve ancestor qualification where available.

## Important findings

4. **An adjacent labeled field becomes part of a string value.** At `src/docjson/extraction.py:100`, the capture consumes the entire recognized line. On a PDF with Tracking: A23 at x=45 and Date: 2026-12-02 at x=330 on the same baseline, asking only for Tracking accepted `A23 Date: 2026-12-02`. Use geometry to isolate the value or flag such rows for review. The next printed label need not appear in the requested schema.

## Minor findings

5. **A tiny nonzero decimal can become an accepted zero.** At `src/docjson/extraction.py:31`–`:38`, the digit-count check does not bound the decimal exponent. I generated a native Rate field containing a zero, a decimal point, 325 zeros and a one. It accepted 0.0 with the nonzero source text as evidence. Check that converting to the emitted JSON number preserves the decimal value, or issue a review result for values outside the supported range.

6. **The example picker can display one document alongside another document's download.** In `src/docjson/static/index.html:37`, loading an example updates the selected PDF and status while retaining lastResult, the rendered evidence, and both download buttons from the last extraction. After extracting the native invoice and loading a shipping example, the enabled accepted-JSON download still points at the invoice until another extraction starts. Invalidate or explicitly label the previous result when inputs change. This finding follows directly from the handlers. Browser interaction was outside the review's authorization.

## Scope and quality verdict

- I used the implementation plan, intent, decisions, architecture, review package, current source, tests, deployment configuration, and evaluation reports. I ran six focused extraction checks through the real local pipeline with disposable native PDFs, plus the schema-subset check on the committed invoice. The load assumption is a single-user loopback demo with two extraction slots.
- Schema compilation precedes PDF parsing. The supported-keyword check excludes references, accepted candidates pass original-schema validation, and the OCR and experimental model paths withhold publication. The container configuration provides documented CPU, memory, PID and tmpfs limits. The architecture and management documents accurately distinguish synthetic results from a real-supplier pilot.
- The prior run recorded 34 Windows passes, 33 Linux passes with one optional skip, separate offline model inference and Compose HTTP checks. I used those supplied results and did not rerun the complete suites or inspect a live browser. The nine-document results remain accurate for that corpus. The extra probes expose failure modes that the corpus does not exercise.
- I declined to judge financial-posting readiness, arbitrary supplier layouts, external accuracy, license clearance or multi-tenant load. The spike explicitly defers them and the available fixtures cannot establish them. Final pushed HEAD and CI belong to the implementation owner's post-fix verification.
- **Verdict:** Resolve findings 1–4 before signing off on native acceptance. The fixes may conservatively route uncertain cases to review. Address the decimal conversion and stale-download behavior with small targeted changes where possible.
