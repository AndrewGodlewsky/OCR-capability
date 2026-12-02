# Best-effort independent review disposition

A fresh reviewer inspected the changes from `0247487`, replayed saved public outputs and reproduced image-size behavior. No critical issue was found; all five important groups were fixed with regression tests. No second review was used to substitute for verification.

| Finding | Resolution and verification |
|---|---|
| Strict conflict handling discarded all alternatives | Opt-in label candidate collection preserves grounded alternatives; strict still abstains. `test_conflicting_labels_survive_best_effort_but_strict_still_abstains` failed before/passed after. |
| One span filled incompatible model roles without a flag | Every owner gets ambiguous status and peer pointers. `test_shared_evidence_marks_every_role_ambiguous` failed/passed. |
| Overlapping windows lost higher scores | Best-effort retains maximum per span; legacy mode preserves first. `test_best_effort_keeps_maximum_score_across_overlapping_windows` failed/passed. |
| Async input replacement could expose old downloads | Version guards discard stale loads and block extraction during pending loads. Two deferred-promise Node regressions failed/passed. |
| Under-limit JPEG inflated beyond PDF cap; child-owned converted file could survive kill | Removed intermediate file completely. Direct bounded image OCR shares the existing conversion to canonical text. New camera-image regression, EXIF geometry checks and real PNG integration passed. |

Contract details also corrected: disclose 0.5 proposal floor; ties use physical source order; unresolved arrays have missing status; whole-job timeout provides no partial result. These affect data interpretation, so they were handled as correctness details. Model calibration, general table reconstruction, arbitrary JSON Schema, production security and manual browser verification remain explicitly outside this extension; their cost is that these candidates cannot be represented as approved transactions or calibrated probabilities.

Full verification is recorded in [verification](verification.md); [score limitations and replay](best-effort.md) are part of the public contract.
