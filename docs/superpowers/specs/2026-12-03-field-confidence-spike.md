# Field confidence spike

The owner approved the proposed extraction, verification, calibration and targeted re-reading experiment. Implement it as `spikes/field-confidence`, preserving both existing spikes. Work on main is explicitly authorized. This design records implementation choices; it does not imply that calibrated confidence is already established.

## Experiment and contract

Compare (A) NuExtract3 with deterministic source/schema checks, (B) the identical candidates with a separately trained and calibrated local correctness classifier, and (C) bounded visual re-reading before separately fitted confidence estimation. Preserve raw responses, typed proposals, evidence-grounded data and filtered views. Never confuse filtering gains with corrected extraction. `payload` remains null. Per-field metadata is keyed by escaped JSON Pointer; probability is unavailable outside the calibration model's admitted domain. Experimental estimates and their calibration scope are explicitly named. Repeated equal rows remain separate and ordered. Unknown completeness blocks automatic approval regardless of confidence.

Implementation ruling before public benchmarking: C measures bounded scalar correction and disagreement filtering; it does not reuse B's fitted confidence model. Separately fitting C is deferred until correction demonstrates a benefit and enough representative errors exist. Array-index-only rereading failed the fictional smoke and is excluded until stable physical-row association is implemented. This reduces the experiment's claims rather than treating a changed candidate distribution as already calibrated.

Use the existing bounded JSON Schema contract with descriptions, scalar types, nested objects and flat-object arrays. Unsupported schemas fail before document processing; no external references or default-value invention. Reader evidence checks transcription and association signals, not real-world truth. Arithmetic checks apply only to explicitly supported relationships and never rewrite a printed value. A verifier cannot discover a missing row solely by checking returned values.

## Hardware and runtime

Observed hardware: NVIDIA RTX 5080, 16,303 MiB VRAM, driver 617.14; local Linux Docker VM approximately 15.5 GiB RAM. Start with the publisher's NuExtract3 Q8_0 GGUF plus BF16 vision projector, pinned llama.cpp, CUDA on this GPU and an explicit CPU mode. Quantization differs from publisher BF16 evaluations and must be recorded. Prefer this smaller runtime over loading a large Python GPU stack within the VM. No model will be downloaded at runtime.

Each document runs in its own Docker no-network namespace, UID/GID 10001, all capabilities dropped, no-new-privileges, read-only root/input/model mounts, bounded tmpfs, four CPUs, 10 GiB RAM, no swap and a 600-second deadline. CUDA exposure is explicit; CPU mode exposes no GPU. Keep the model endpoint on unpublished internal loopback. Verify a local Docker endpoint before passing documents. Do not pass host credentials or mount the Docker socket. Track engine/source/model/image hashes, wall time, peak host/container memory where available and sampled GPU memory with attribution limits. Audit actual model inference and descendants under native-call monitoring; include deliberate blocked IPv4/IPv6 probes and missing-asset behavior. Host/browser controls remain outside this boundary.

## Reading and verification

Use NuExtract3 on ordered rendered page groups, preserving page coverage and rejecting truncated generation rather than repairing it. Start non-thinking, deterministic decoding, one job at a time. Retain image/crop transforms. Independent native PDF text and local Tesseract words/boxes supply evidence and verification features; there is no PaddleOCR dependency in this first experiment. PaddleOCR remains a later controlled reader comparison. Every processed page is accounted for; conflicting scalar proposals stay unresolved, arrays concatenate in page order without value-based deduplication. Table continuation and packet business scope can remain unknown.

Targeted re-reading selects a bounded number of uncertain candidate fields using observable signals only, never truth labels. It sees the source page/crop and field description. Preserve the original and revised values, costs and disagreement; re-reading must not silently replace contradictory evidence. Freeze selection rules before full comparison. Record failure and partial progress separately from comparable deadline outcomes.

## Confidence data and metrics

Create a versioned fictional corpus with exact generator truth and predeclared document/layout groups. Assign disjoint train, calibration and test groups before inference; originals/scan variants and related layouts stay together. Use these labels to demonstrate fitting and calibration. They do not establish calibration on real supplier documents. Keep the 24 original public PDFs and ten variants unchanged for historical extraction comparison and a separately described synthetic-to-public confidence transfer test; these are seen development documents, not a new holdout.

Start with logistic regression on source ambiguity, OCR/native agreement, nearby field labels, value type, normalization, conflicts and image/coverage signals. Do not use truth, filename, document identity or test-set statistics as features. Compare rules-only with learned scores and sigmoid calibration fitted on separate groups. One-class or insufficient datasets produce explicit unavailable outcomes. Select thresholds on calibration groups only; report untouched test and public transfer results separately. No production probability claim follows from a synthetic or small sample.

Use the unchanged `nonnull-ordered-v1` scorer for values, extras, ordered rows, tables and exact documents. Report originals and variants separately. Confidence reports include Brier score, reliability bins, retained precision/coverage, error detection and document-group uncertainty where meaningful. Undefined precision stays null. Give fixed-threshold results as experiments, not achieved acceptance guarantees. Include unsupported and missing fields, runtime errors and timeouts in extraction denominators. A schema-valid value without evidence stays an unapproved proposal.

## Completion evidence

Runnable CLI, independent lock/Dockerfile, agent handoff, setup-only pinned provisioning, regression tests, actual GPU model smoke, offline CPU portability check, full frozen-corpus comparison, confidence train/calibration/test experiment, targeted-reread comparison, native-call privacy report, management summary, architecture diagram and reproducible report commands. Preserve all failed attempts. If a hardware/data limitation prevents a claim, implement/test the path, record the observed limitation and do not rename a skipped experiment a pass. Commit/push main and verify exact-head CI.
