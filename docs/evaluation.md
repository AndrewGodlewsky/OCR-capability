# What the spike has actually demonstrated

## Current findings

The development corpus has nine fictional PDFs: invoice, packing list and shipping document, each rendered as native text, scanned pixels and mixed native/raster content. All use known development layouts. None is a supplier holdout or a customer document.

| Measure | Windows CPU | Linux Docker CPU, network disabled |
|---|---:|---:|
| Documents evaluated | 9 | 9 |
| Accepted payloads | 3 | 3 |
| Exact accepted payload matches | 3 | 3 |
| Review outcomes | 6 | 6 |
| False acceptances observed | 0 | 0 |
| Median pipeline time | 3.194 s | 2.200 s |

These timings are single-run observations, including pipeline/OCR initialization but excluding child-process launch and HTTP transfer. They are not p95, throughput, cold container startup or production sizing measurements. Linux runs were limited to 4 CPU cores and 4 GB memory; no GPU was used. Host hardware and background load were not controlled.

Source reports: [Windows](evaluation-cpu-windows.json), [Linux](evaluation-cpu-linux.json). Raw candidate fields remain imperfect. On Windows, six of nine complete candidates matched truth and 168 of 171 expected leaf values matched; three OCR field errors remained for human review. Do not interpret this small, known-template result as a production accuracy estimate.

## The failed experiment that changed the policy

The [initial evaluation](evaluation-initial-unsafe.json) automatically accepted eight documents, including two incorrect scanned shipping payloads. Schema checks and OCR confidence did not catch those mistakes. D007 now holds every OCR/mixed document for review. This reduces false acceptance in the observed set by reducing automatic coverage; it does **not** repair OCR or demonstrate calibrated accuracy.

A separate regression exposed silent omission of native table continuation pages without headers. The spike now requires table-header coverage on every page when an array is requested. Cover pages and unsupported continuations need review rather than publishing incomplete rows.

## GLiNER2 CPU experiment

GLiNER2 2.2.0 loaded the pinned `fastino/gliner2-base-v1` snapshot using local files. The bundle contains 845,067,152 bytes; the tensor file is 833,938,108 bytes. This is file storage, not measured loaded memory. Snapshot and hashes: [manifest](models/gliner2-base-v1.json).

The initial generic entity label produced [wrong currency and amount candidates](models/gliner-initial-suggestions.json), despite high scores. Using meaningful schema field paths yielded [five correct scalar suggestions](models/gliner-suggestions.json) on this one invoice, taking 7.218 seconds for the experiment including model initialization. This is a one-document sanity check, not evidence of general schema understanding.

Actual model initialization and identifier inference passed both a test blocking socket connections and a Linux Docker run with `--network none`. Tests also reject corrupt model files and non-grounded spans. Each model input is checked using the installed processor's actual encoded token count before inference. Over-budget windows are reported; they are not silently truncated. Suggestions still cannot prove full-field coverage, especially across windows or the checkpoint's eight-word span limit.

The optional model remains a CLI experiment for scalar candidates. It does not approve output, reconstruct line items, or run by default in the upload service. CPU-only PyTorch is locked; GPU behavior is untested.

## Verification performed

- Python tests cover schema rejection/bounds, exact native extraction, nested fields, missing/optional/nullable/default behavior, ambiguity, date parsing, 27 repeated line-item rows across pages, provenance, real scanned/mixed OCR, and continuation omission.
- API tests cover real child-process extraction, invalid uploads, optional bearer authentication, known sample routes, declared and streamed body bounds, timeout termination and non-disclosing worker failure.
- Linux container tests execute with all networking disabled. The default image omits model weights and skips the optional real-model test; a separate model image verifies actual inference offline.
- Real HTTP requests against the running Compose service processed native, scanned and mixed invoices and matched candidate truth. Static UI HTML was served successfully.
- The fictional invoice PDF was rendered and visually inspected. Browser interaction/layout has not been manually verified; no browser UI was controlled.

One upstream PyTorch JIT deprecation warning appears during model loading. It does not fail inference. The baseline tests do not need PyTorch.

Final independent-review fixes added six native regression cases and two UI state tests. Windows passed 40 tests; offline Linux passed 39 with one optional-model skip. See [verification and review disposition](verification.md). These adversarial cases complement the nine-template demonstration and are retained in the narrative.

## Reproduce and extend

Run the README's test/evaluation commands. `evals.run` exits nonzero if it observes a false acceptance. Review count, candidate correctness and exact matches are reported separately; a zero false-acceptance count alone is insufficient because a system can simply decline everything.

Next: use authorized real PDFs, freeze truth before extraction, hold out complete supplier layouts, add degraded scans/rotations, measure field and row association separately, and report review effort and uncertainty. Preserve failed outcomes. Do not tune truth or omit hard cases to improve the score.


## Public benchmark extension

The [24-original public benchmark](public-benchmark.md) supersedes the known-template demonstration as evidence of generalization: 77/486 values and 5/58 complete rows matched, with zero complete candidates and all documents held for review. Ten controlled derivatives are reported separately. On a preregistered 61-scalar comparison, GLiNER2 top suggestions matched 25 values versus seven for the label baseline, but 36 model top choices were wrong. These are convenience-sample findings, not production accuracy. See the report for source evidence, per-document failures, timings and reproduction.
