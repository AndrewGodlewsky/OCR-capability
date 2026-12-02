# Evidence for a learned extraction-error classifier

Research checked December 2, 2026. No classifier was trained or benchmarked here. See [local model options and proposed experiment](correctness-classifiers.md).

## What the papers establish

[HYCEDIS](https://arxiv.org/html/2206.02628) directly studies whether an extracted field is correct, combining OCR, text, structural and image-anomaly signals. Its reported SROIE error-discrimination AUC is 0.8812; transfer to CORD is 0.7745. The Japanese in-domain/out-of-domain pair drops from 0.9012 to 0.6190. These are ranking metrics, not percentages of fields safe to accept. The public transfer evaluation covers only the shared `total` key. This supports researching a combined verifier while highlighting substantial layout/domain risk; it does not prove arbitrary-schema generalization or local CPU performance.

[ConfBERT](https://arxiv.org/html/2409.04117v1), section 4.3, adds OCR confidence to a text classifier for detecting erroneous OCR boxes. It often improves over plain BERT, but improvements are not universal or always significant; simple OCR-confidence thresholds win some comparisons. This argues for an inexpensive threshold baseline before adding a neural verifier. It detects transcription errors, not complete business-field or table correctness.

[Selective QA under domain shift](https://aclanthology.org/2020.acl-main.503/) trains a separate error predictor to choose when to abstain. It reports answering 56% rather than 48% of questions at 80% accuracy in its QA evaluation. This is supporting evidence for selective prediction, not an invoice performance forecast.

[Calibration research](https://proceedings.mlr.press/v70/guo17a.html) and the [scikit-learn calibration documentation](https://scikit-learn.org/stable/modules/calibration.html) distinguish predictive scores from reliable probabilities. Fit a classifier on training examples, calibrate on disjoint examples, then evaluate on untouched source/layout groups. Calibration cannot recover missing facts and should not be confused with a new correctness signal.

## A directly relevant recent claim that needs clarification

[ExtractConf v1](https://arxiv.org/html/2606.24420v1) describes a CatBoost classifier over 40 signals from two extraction calls, OCR and geometry. Its experiment uses GPT-4o and AWS Textract, so the measured system is incompatible with this project's local-only requirement. It processes 1,339 DocILE fields, including 267 test fields; this is not an evaluation over all 6,680 documents in the dataset. Its CORD recalibration uses CORD labels through cross-validation, which is different from label-free transfer.

More seriously, section 6.2 reports 99.1% retained accuracy at 80% coverage from 73.3% base correctness. Under ordinary filtering of the same unchanged predictions, retained precision cannot exceed `0.733 / 0.80 = 91.625%`. The stated figures therefore need different denominators, changed predictions or correction. This is our arithmetic consistency check, not an allegation about intent. Do not use that headline to forecast success. The multi-signal design is a research lead; the quantitative claim is unresolved.

## Recommendation and success criterion

Begin with a small local feature classifier, such as logistic regression, against rules-only and raw-score thresholds. Use real errors from a frozen extractor: OCR quality, evidence ambiguity, field/region compatibility, normalization changes, row issues and optional independent-reader disagreement. A small NLI verifier can contribute a support score, but cannot certify that OCR text matches the pixels. Keep identifier/date/amount and wrong-party examples in the negative set, including plausible-looking mistakes.

Evaluate classification separately from candidate reranking or re-extraction. Filtering can remove mistakes; it cannot create an answer the extractor missed. Reranking may improve recall only when a correct alternative exists. Re-reading is a separately budgeted processing step with its own measured errors and cost.

Choose thresholds on calibration data. On unseen publishers/layouts, compare retained coverage at fixed field precision and errors captured at fixed review budgets, with uncertainty grouped by document/supplier. Report per-family and critical-field failures, calibration reliability, CPU cost and missing/table completeness separately. The original 61 observed scalar predictions are development evidence, not enough to certify rare-error thresholds.

Our assessment: worthwhile and feasible as a bounded review-routing and candidate-selection experiment; unsupported as a universal correctness oracle or a substitute for improving extraction. Runtime remains offline, approval payloads stay null, and probability remains unknown unless the versioned calibration experiment supports it.
