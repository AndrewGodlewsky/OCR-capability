# Verification and independent review disposition

| Final code check | Observed result |
|---|---|
| Windows Python suite, including optional model | 40 passed; one upstream PyTorch deprecation warning |
| Linux Docker suite, network none, 4 GB / 4 CPU | 39 passed; 1 optional-model skip (weights omitted from baseline image) |
| Real model initialization/inference in separate Linux container, network none | Passed; expected identifier returned |
| Upload UI handler tests in Node, without browser control | 2 passed |
| Ruff lint/format and Git whitespace | Passed |
| Local Markdown links | Passed |
| Real Compose HTTP requests | Native accepted; scanned/mixed review candidates matched invoice truth |
| Browser visual/interaction check | Not performed; owner can follow README walkthrough |

The first GitHub Actions run on `8dc2762` passed lint, formatting, offline container tests and corpus evaluation. Final fixes trigger the same workflow plus UI state tests; remote status is checked at handoff. CI does not download model weights.

The rebuilt live HTTP service also accepted the native invoice and rejected publication when its schema requested only SKU from the wider table. The [post-fix offline Linux evaluation](evaluation-final-linux.json) again recorded 3 exact accepted payloads, 6 review outcomes, 6 exact candidates and no false acceptance across 9 fictional documents (median 2.123 seconds).

## Review findings and fixes

The [fresh review](independent-review.md) found four material false-acceptance paths plus two smaller issues. All were treated as correctness/data-association issues and resolved in one fix pass. No material finding was waived.

| Finding | Fix and regression evidence |
|---|---|
| Colon silently truncates table | Preserve aligned colon-containing rows; uncertain summary boundaries need review. `test_colon_in_description_does_not_drop_rows` failed before and passed after. |
| Unrequested columns contaminate SKU | Unmapped physical headers block publication. `test_unrequested_table_columns_do_not_bleed_into_sku` failed before and passed after. |
| Same span fills multiple parties/arrays | Contested exact spans need review. Separate party-role and duplicate-array tests failed before and passed after. |
| Neighboring label enters string value | Detect apparent inline labels. `test_side_by_side_labels_do_not_become_one_value` failed before and passed after. |
| Tiny nonzero number becomes zero | Decimal/JSON-number round-trip must preserve value. Underflow regression failed before and passed after; regraded as correctness. |
| Changed inputs retain old download | Clear results/downloads on input changes; discard stale in-flight responses. Two Node handler tests failed before and passed after; regraded as data-association risk. |

Reviewer scope exclusions were adjudicated as follows: financial posting, arbitrary supplier accuracy, final license clearance and multi-tenant load remain unproved production gates. This is acceptable for a spike, with the cost that it cannot be represented or deployed as a production approval service. The roadmap/issues retain that work. Remote HEAD/CI are the implementation owner's verification responsibility.

## Limits

Conservative rejection is not general document understanding. Cover pages, headerless tables, subset-column schemas, inline labels, ambiguous roles and unusual numbers may require review. Known synthetic templates do not calibrate unseen documents. Scanned candidates still contain OCR errors. No GPU, real supplier holdout, sustained load, full appliance license/SBOM review, visual browser check or production security certification was performed.
