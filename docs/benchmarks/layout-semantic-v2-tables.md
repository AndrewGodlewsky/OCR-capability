# Full-schema comparison: measured tables

Experiment: `docling-nuextract-full-v2`. Scorer: `nonnull-ordered-v1`. Generated from the complete JSON report; all 34 attempts count.

Originals and correlated variants are reported separately. This corpus is previously observed development data. Grounded means source-backed; it does not establish the correct business role or calibrated confidence.

## Originals

| View | Correct / requested | Recall | Precision | Returned | Wrong | Missing | Extra | Exact ordered rows | Exact tables | Exact documents |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Historical baseline | 77/486 | 15.8% | 33.8% | 228 | 101 | 308 | 50 | 5/58 | 1/14 | 0/24 |
| New grounded candidate | 153/486 | 31.5% | 67.4% | 227 | 66 | 267 | 8 | 10/58 | 0/14 | 0/24 |
| New typed proposals before evidence filtering | 222/486 | 45.7% | 58.6% | 379 | 111 | 153 | 46 | 11/58 | 0/14 | 1/24 |

Typed proposals are normalized valid values with recognized physical row IDs, not raw model accuracy. Unknown/duplicate/malformed row proposals are counted below. Empty containers and nulls are not scalar predictions.

By correct-value count per document, the new grounded path improves 10, regresses 6, and ties 8. Aggregate field recall weights documents with more requested fields more heavily; mean per-document recall below gives each document equal weight.

| View | Header values | Header precision | Mean per-document recall | Median seconds | Observed p95 seconds |
| --- | --- | --- | --- | --- | --- |
| Historical baseline | 15/156 | 88.2% | 16.7% | 4.0 | 53.0 |
| New grounded candidate | 37/156 | 75.5% | 24.9% | 142.1 | 509.6 |

## Variants

| View | Correct / requested | Recall | Precision | Returned | Wrong | Missing | Extra | Exact ordered rows | Exact tables | Exact documents |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Historical baseline | 20/199 | 10.1% | 40.0% | 50 | 6 | 173 | 24 | 0/27 | 0/9 | 0/10 |
| New grounded candidate | 47/199 | 23.6% | 58.0% | 81 | 24 | 128 | 10 | 3/27 | 0/9 | 0/10 |
| New typed proposals before evidence filtering | 62/199 | 31.2% | 53.0% | 117 | 28 | 109 | 27 | 3/27 | 0/9 | 0/10 |

Typed proposals are normalized valid values with recognized physical row IDs, not raw model accuracy. Unknown/duplicate/malformed row proposals are counted below. Empty containers and nulls are not scalar predictions.

By correct-value count per document, the new grounded path improves 8, regresses 1, and ties 1. Aggregate field recall weights documents with more requested fields more heavily; mean per-document recall below gives each document equal weight.

| View | Header values | Header precision | Mean per-document recall | Median seconds | Observed p95 seconds |
| --- | --- | --- | --- | --- | --- |
| Historical baseline | 10/61 | 83.3% | 10.1% | 5.6 | 6.0 |
| New grounded candidate | 18/61 | 81.8% | 27.7% | 147.7 | 231.1 |

## Originals by family

| Family | Documents | Baseline recall | Baseline precision | New recall | New precision |
| --- | --- | --- | --- | --- | --- |
| bill-of-lading | 3 | 0/39 (0.0%) | no answers | 2/39 (5.1%) | 16.7% |
| invoice | 15 | 70/347 (20.2%) | 37.4% | 140/347 (40.3%) | 76.9% |
| packing-list | 4 | 7/84 (8.3%) | 17.1% | 7/84 (8.3%) | 24.1% |
| shipping-document | 2 | 0/16 (0.0%) | no answers | 4/16 (25.0%) | 100.0% |

## Originals by cohort

| Cohort | Documents | Baseline recall | Baseline precision | New recall | New precision |
| --- | --- | --- | --- | --- | --- |
| annotated_example | 5 | 4/46 (8.7%) | 23.5% | 3/46 (6.5%) | 21.4% |
| packet_stress | 3 | 0/20 (0.0%) | no answers | 0/20 (0.0%) | no answers |
| standalone | 16 | 73/420 (17.4%) | 34.6% | 150/420 (35.7%) | 70.4% |

## All individual attempts

All ordered-row counts use exact expected positions. A completed runtime can still return no useful answers.

| Set / case | Baseline correct | New correct | New wrong / extra | New ordered rows | Status | Seconds |
| --- | --- | --- | --- | --- | --- | --- |
| originals / complex-filedone-scan | 0/36 | 11/36 | 5 / 0 | 0/6 | review_required | 144.3 |
| originals / complex-parseur-stamped | 11/133 | 58/133 | 10 / 0 | 0/18 | review_required | 479.5 |
| originals / complex-gvsu-import | 0/7 | 0/7 | 0 / 0 | 0/0 | review_required | 124.0 |
| originals / complex-pitney-bilingual | 0/6 | 0/6 | 3 / 0 | 0/0 | review_required | 452.7 |
| originals / complex-german-duplicate | 0/7 | 2/7 | 1 / 0 | 0/0 | review_required | 189.5 |
| originals / complex-kchain-trade | 9/13 | 5/13 | 0 / 0 | 0/1 | review_required | 98.9 |
| originals / complex-epa-redacted | 0/4 | 0/4 | 0 / 0 | 0/0 | timeout | 600.5 |
| originals / invoice-sliced | 4/11 | 4/11 | 1 / 0 | 0/1 | review_required | 132.7 |
| originals / invoice-belgium | 3/8 | 1/8 | 0 / 0 | 0/0 | review_required | 135.4 |
| originals / invoice-tcpdf | 5/18 | 13/18 | 0 / 5 | 2/2 | review_required | 139.9 |
| originals / invoice-sectiontotal | 6/31 | 1/31 | 8 / 0 | 0/5 | review_required | 186.8 |
| originals / invoice-nyu | 1/10 | 7/10 | 0 / 0 | 2/3 | review_required | 75.3 |
| originals / invoice-examplepdf | 19/23 | 17/23 | 2 / 0 | 2/4 | review_required | 94.1 |
| originals / invoice-freshbooks | 4/19 | 1/19 | 4 / 2 | 0/3 | review_required | 159.7 |
| originals / invoice-simplyedit | 8/21 | 20/21 | 0 / 1 | 4/4 | review_required | 101.6 |
| originals / logistics-lta-bill | 0/7 | 0/7 | 1 / 0 | 0/0 | review_required | 303.8 |
| originals / logistics-yjit-bill | 0/8 | 0/8 | 0 / 0 | 0/0 | review_required | 49.9 |
| originals / logistics-ovrseas-bill | 0/24 | 2/24 | 9 / 0 | 0/3 | review_required | 195.7 |
| originals / logistics-exportdoc-packing | 7/14 | 1/14 | 3 / 0 | 0/1 | review_required | 134.4 |
| originals / logistics-packlistly-packing | 0/38 | 2/38 | 15 / 0 | 0/4 | review_required | 217.7 |
| originals / logistics-packlistly-vgm | 0/8 | 4/8 | 0 / 0 | 0/0 | review_required | 70.8 |
| originals / logistics-onsemi-packing | 0/8 | 0/8 | 0 / 0 | 0/0 | review_required | 509.6 |
| originals / logistics-fedex-commercial | 0/8 | 0/8 | 0 / 0 | 0/0 | failed | 46.4 |
| originals / logistics-ovrseas-packing | 0/24 | 4/24 | 4 / 0 | 0/3 | review_required | 215.4 |
| variants / invoice-tcpdf--scan216 | 5/18 | 11/18 | 1 / 5 | 1/2 | review_required | 154.8 |
| variants / invoice-tcpdf--lowres | 5/18 | 11/18 | 1 / 5 | 1/2 | review_required | 165.7 |
| variants / invoice-tcpdf--rotated | 2/18 | 4/18 | 2 / 0 | 0/2 | review_required | 140.6 |
| variants / invoice-examplepdf--scan216 | 3/23 | 9/23 | 3 / 0 | 1/4 | review_required | 101.5 |
| variants / invoice-examplepdf--lowres | 3/23 | 1/23 | 4 / 0 | 0/4 | review_required | 98.3 |
| variants / invoice-examplepdf--rotated | 2/23 | 7/23 | 2 / 0 | 0/4 | review_required | 105.1 |
| variants / logistics-ovrseas-bill--scan216 | 0/24 | 1/24 | 9 / 0 | 0/3 | review_required | 199.3 |
| variants / logistics-ovrseas-bill--lowres | 0/24 | 1/24 | 2 / 0 | 0/3 | review_required | 231.1 |
| variants / logistics-ovrseas-bill--rotated | 0/24 | 0/24 | 0 / 0 | 0/3 | failed | 26.9 |
| variants / complex-epa-redacted--page2 | 0/4 | 2/4 | 0 / 0 | 0/0 | review_required | 191.6 |

## Failures, unresolved work and resource observations

| Runtime/result status | Documents |
| --- | --- |
| failed | 2 |
| review_required | 31 |
| timeout | 1 |

Zero non-null grounded values: 6/34. Cases: `complex-gvsu-import`, `complex-epa-redacted`, `logistics-yjit-bill`, `logistics-onsemi-packing`, `logistics-fedex-commercial`, `logistics-ovrseas-bill--rotated`.

| Recorded issue (documents) | Count |
| --- | --- |
| packet_and_row_continuation_not_implemented | 31 |
| confidence_not_calibrated | 31 |
| ocr_native_origin_not_resolved | 31 |
| coverage_not_certified | 31 |
| business_roles_not_verified | 31 |
| row_completeness_unknown | 22 |
| shared_source_roles | 4 |
| invalid_model_json | 3 |
| conflicting_values | 3 |
| spanning_or_inconsistent_rows | 1 |

| Typed row rejection | Count |
| --- | --- |
| duplicate_rows | 0 |
| malformed_rows | 0 |
| unknown_rows | 0 |

| Stage | Cases with a reported peak | Largest observed cgroup peak (GiB) |
| --- | --- | --- |
| parser | 32 | 2.791 |
| semantic | 31 | 4.360 |

Total new elapsed case time: 104.6 minutes. Model calls retained in completed-worker results: 110; evaluated tokens: 364872; predicted tokens: 28172. Killed jobs may have consumed unreported calls/tokens and peak memory; these are lower-bound observations, not complete metering.

Containers run sequentially with four CPUs, 6 GiB memory/no swap and one 600-second document deadline. Cold startup is included. Historical baseline native-Windows timing is not a matched performance control. See the environment JSON for host/VM details.

Source-span checks verify retained canonical evidence. They do not independently prove OCR correctness, field meaning, or complete tables. All approval payloads remain null; zero automatic acceptance is not proof of safe automation.
