# NuExtract3 and field confidence: third spike

NuExtract3 substantially improves extraction on the existing public development corpus. The independent evidence layer still withholds many correct values. The separate confidence fit is unavailable because its fictional training data produced no errors. Scalar rereading regressed five values and is off by default.

Use the [runbook](../spikes/field-confidence/README.md) for local testing, the [architecture diagram](diagrams/08-field-confidence.html) for the process, the [side-by-side tables](benchmarks/field-confidence-v2-tables.md) for every case, and the [eight-slide briefing](presentation/confidence.html) for management. The [machine-readable A report](benchmarks/field-confidence-v2-a.json) retains complete cases and provenance. Root Compose still runs the original demo; the third spike is a separate batch CLI.

## Comparable extraction outcome

| Same 24 original documents | Baseline | Layout-semantic | NuExtract3 |
|---|---:|---:|---:|
| Correct typed proposal values | Not separately comparable | 222/486 | **471/486** |
| Correct source-checked values | 77/486 | 153/486 | **272/486** |
| Correctness of returned source-checked values | 33.8% | 67.4% | **97.1%** |
| Correct complete rows in proposals | Not separately comparable | 11/58 | **51/58** |
| Correct complete rows after source checks | 5/58 | 10/58 | **6/58** |
| Exact proposal documents | Not separately comparable | 1/24 | **18/24** |
| Exact source-checked documents | 0/24 | 0/24 | **0/24** |

NuExtract3 returns 484 non-null proposals, of which 471 are correct: 97.3% precision and 96.9% requested-value recovery. These are typed proposals, not approved facts. Source checking returns 280 values, of which 272 are correct. It removes five wrong proposals but also withholds 199 correct ones. This is why “more checks” must be assessed against both precision and useful coverage.

On the ten correlated variants, NuExtract3 proposals recover 191/199 values, with 21/27 complete rows and 7/10 exact documents. Source checking retains 117 correct values out of 118 returned, with 6/27 complete rows and no exact document. These are transformations of four originals, not ten new supplier layouts.

All 34 A jobs completed within the fixed deadline. Failures would remain empty attempts in the denominator. Scoring is the unchanged `nonnull-ordered-v1`: null means abstention, extra predictions cost precision, and complete rows must match in physical order. Historical reports, labels and original PDF bytes remain unchanged. Proposal normalization differs across pipelines, so each proposal view is explicitly identified; grounded views retain the original acceptance/evidence distinctions.

## What still goes wrong

Seven of the 13 wrong original proposal values are strict typography differences in one packing list: hyphen versus en dash and `x` versus the multiplication sign. These may be low business risk, but the requested strings preserve printed text, so the scorer still counts them wrong. We did not normalize labels or weaken scoring after observing the output.

Other errors matter more: a subtotal was confused with a different amount, a delivery reference attached to the wrong row, a carry-forward heading entered a description, part of a service description was omitted, an email address lost a character, and a currency prefix disappeared. Two requested location fields were absent from the long packet result. Rotated variants introduced identifier/marks errors and truncated descriptions/references. There were no extra predicted rows in A, but successful row counts do not prove future packet/table completeness.

Source evidence can fail in either direction. A correct value may have several printed occurrences or may not match OCR's reading order. A wrong or incomplete value may still match recognized text. The model supplies stronger proposals; the current word matcher is not a reliable substitute for field-role and physical-cell association. It remains deliberately conservative and all outputs require review.

## Confidence experiment

The frozen fictional corpus contains 48 documents across 12 preassigned layout groups: 24 training documents, 12 calibration documents and 12 test documents. Related scan variants stay together. It is small and shares one generator; it is not a supplier holdout.

The fitting path uses observable features only, a small logistic classifier and a separately fitted sigmoid. It requires sufficient examples of both correct and wrong returned fields in training and calibration. Missing fields do not become fabricated error examples, and source-withheld but correct values are not mislabeled as wrong. An insufficient fit produces unavailable confidence. No production probability is inferred from unit tests or synthetic data.

The complete run produced **426 correct training proposals and zero wrong ones**, followed by **213 correct calibration proposals and zero wrong ones**. The untouched test groups also produced 213 correct non-null proposals and zero errors. The fictional documents were too easy to supply the negative examples required by the fitting procedure. All 48 proposal documents were exact; the 12 intentionally absent purchase-order values were null and were not counted as returned training examples.

The fit therefore reports **unavailable**. No fitted field probabilities, Brier score, confidence thresholds or confidence-filtered extraction gain are claimed. This is a data limitation, not evidence that classifiers cannot work. The full-case filtering/scoring path is regression-tested, but it cannot establish empirical performance without a fitted model. Artificial balanced fixtures separately exercise logistic fitting and calibration for implementation/privacy testing; those fixtures are not accuracy evidence. [Calibration record](benchmarks/field-confidence-v2-calibration.json), [fictional results](benchmarks/field-confidence-v2-synthetic.json).

## Scalar re-reading experiment

The first fictional smoke showed that array-index-only rereading could corrupt correct table cells. That attempt is preserved. Before the full benchmark, the final arm was restricted to at most four uncertain scalar fields with observable source locations. It retains original/revised proposals and withholds disagreements. It does not infer a physical row from a JSON array index.

The C run uses the same public documents and separate fresh jobs, so a reread timeout cannot erase a completed A result. Correction counts are relative to C's own initial proposal, separating actual changes from confidence filtering. Across 93 scalar reread calls, five proposals changed: **zero fixes and five regressions**. Originals fell from A's 471/486 correct proposals and 18 exact documents to C's 468/486 and 15 exact documents. Variants fell from 191/199 to 189/199. Source-matched values fell from 272 to 271 on originals and from 117 to 115 on variants; wrong source-matched counts stayed eight and one respectively. All 34 jobs completed. Median wall time across all cases rose from 13.5 seconds in A to 16.9 seconds in C. The [C report](benchmarks/field-confidence-v2-c.json) retains each change.

This full-page scalar reread approach did not improve the result. Keep it off by default; a physical-region or independently trained verifier would need a new controlled experiment. Do not replace these measured regressions with the model's agreement rate.

## Runtime and privacy

The GPU run uses an RTX 5080 with 16 GB VRAM, four container CPUs, 10 GiB RAM, a 600-second document deadline and a verified read-only local Docker model volume. A's median original-document wall time is about 13.8 seconds, including a fresh container, asset checks, OCR and model startup. The older CPU measurements are different hardware/setup profiles; this is not a controlled speedup claim.

The separate final-source CPU engine returned an exact 17-value fictional proposal in **120.2 seconds**, using the verified local Docker model volume and no GPU. One quantity remained withheld by source ambiguity. This is a single portability smoke, not a CPU corpus benchmark. The earlier host-mounted smoke took 175.9 seconds under a different storage/source profile. GPU memory samples include other activity on the visible device and are not exclusive per-process VRAM measurements.

The final-image native audit has exercised real OCR, model inference, scalar rereading and experimental parameter inference. It observed zero forbidden network initiations, only loopback, and blocked deliberate external IPv4/IPv6 probes. Missing assets failed before inference without a download attempt. The [privacy review](security/spike3-privacy.md), [audit receipts](security/spike3-runtime-audit.json) and [runtime inventory](security/spike3-runtime-inventory.json) state the measured paths and boundaries. This is not whole-PC certification or enterprise readiness.

## Reproducibility and next decision

The official Q8 weights, BF16 image projector, engine revision, source hashes, image identity and runtime inventory are recorded. The fictional PDF bytes are archived because Linux regeneration changed raster bytes; [restore exact fixtures](../bench/field-confidence/README.md) for replay. Keep every new intervention under a separate experiment namespace and preserve unsuccessful runs. A [saved-output replay](benchmarks/field-confidence-v2-verification.json) reproduced all 116 case scores, aggregates, corrections and raw-result hashes exactly, and confirmed the frozen package source inventory and unchanged historical comparison hash.

The evidence supports retaining NuExtract3 as the next extraction baseline. The next investment should improve physical evidence/row association and collect representative supplier errors for confidence fitting and a fresh holdout. Adding a numerical confidence field without that data would not answer the developer's threshold question. Human review, completeness controls and the separate enterprise/security roadmap remain necessary.
