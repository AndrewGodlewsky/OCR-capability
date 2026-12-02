# Comparing the layout/semantic spike with the baseline

The new path recovered **153 of 486 requested values (31.5%)**, compared with **77 (15.8%)** for the baseline on the same 24 original documents. It is a real improvement in partial extraction, but it produced **no fully correct document or table**. It is not ready for unattended use. All 24 originals and ten controlled variants have now been attempted. The earlier scalar smoke tests are not this comparison.

## Results on all 24 originals

| Measure | Historical baseline | Layout + semantic v2 |
|---|---:|---:|
| Correct requested values | 77 / 486 (15.8%) | 153 / 486 (31.5%) |
| Correctness among returned values | 33.8% | 67.4% |
| Returned values | 228 | 227 |
| Correct ordered rows | 5 / 58 | 10 / 58 |
| Fully correct tables | 1 / 14 | 0 / 14 |
| Fully correct document candidates | 0 / 24 | 0 / 24 |
| Runtime failures / timeouts | 0 | 2 |
| Median document time | 4.0 seconds | 142.1 seconds |

The old timings are historical native-Windows measurements; the new timings are cold Linux-container observations. This is not a matched speed comparison. New time includes startup and failures under four CPUs, a 6 GiB ceiling and a ten-minute document deadline.

The gain is uneven: ten documents improve, six regress and eight tie by correct-value count. One large invoice contributes 47 of the 76 net additional correct values. Giving every document equal weight, average recall rises from 16.7% to 24.9%. Extra rows and omitted fields still prevent complete usable documents.

Header coverage also trades off against reliability. Correct header values rise from 15/156 to 37/156, but header precision falls from 88.2% to 75.5%; wrong returned headers rise from two to 12. Overall field precision is therefore not a safe acceptance threshold for an individual field.

The separately scored typed-proposal view contains 222/486 correct values (45.7%) and one exact candidate before evidence checks. This view already applies type, row-identity and reconciliation rules; it is **not raw model accuracy**. Its sole exact candidate is the weight declaration. No approval payload or calibrated probability is produced.

One timeout is the 46-page EPA packet. The FedEx failure is an integration defect: a parser warning preceded JSON and the next worker failed before model inference. The frozen result retains that failure. The transport correction and [completed separate retest](spike2-transport-retest.md) leave the original comparison result unchanged.

## Ten correlated variants

| Measure | Historical baseline | Layout + semantic v2 |
|---|---:|---:|
| Correct requested values | 20 / 199 (10.1%) | 47 / 199 (23.6%) |
| Correctness among returned values | 40.0% | 58.0% |
| Correct ordered rows | 0 / 27 | 3 / 27 |
| Fully correct tables | 0 / 9 | 0 / 9 |
| Fully correct document candidates | 0 / 10 | 0 / 10 |
| Runtime failures | 0 | 1 |
| Median document time | 5.6 seconds | 147.7 seconds |

The variants reuse four originals; they are not ten independent supplier layouts. The isolated EPA invoice page yields 2/4 values in 191.6 seconds, whereas its complete 46-page packet times out with 0/4. The rotated bill-of-lading variant hits the same parser-output defect as FedEx and remains a failure in this frozen comparison.

The [complete JSON report](benchmarks/layout-semantic-v2.json), [generated tables with all 34 attempts](benchmarks/layout-semantic-v2-tables.md), and [failure analysis](benchmarks/layout-semantic-v2-analysis.md) provide exact counts, family/cohort breakdowns, resource observations, hashes and limitations. [Eight-slide management comparison](presentation/comparison.html) and [new architecture diagram](diagrams/07-layout-semantic.html).

## What to change next

1. Improve the source-reference contract and preserve coherent reading units. The import form loses correct proposals to invalid IDs; the fragmented bilingual invoice consumes eight calls without a correct answer.
2. Select relevant tables/rows and join genuine continuations. Correct items plus tax/total summary rows still produce an incorrect item list. A classifier is worth testing for this narrow role, but its success is not yet measured.
3. Add explicit packet scope and a recovery path for missing parser text. Page selection, blank OCR output and conflicting business roles are different failure modes.
4. Keep the baseline available, then freeze changes and test unseen supplier layouts with agreed critical fields and measured review time. Calibrated confidence and production operations remain separate gates.

The JSON transport defect was corrected separately. Both affected cases now complete and require review: FedEx returns 1/8 correct grounded values in 466.9 seconds; the rotated bill returns 0/24 in 186.9 seconds. Their typed proposals contain 5/8 and 1/24 correct values respectively. This fixes the integration failure, not document understanding or the dropped table cells. The [separate retest and reproduction instructions](spike2-transport-retest.md) preserve these observations without changing the 34-case totals.

## Interrupted first run

The first full-schema run (`docling-nuextract-full-v1`) was stopped after eight completed cases. Review found that the Docling adapter repeated an entire merged text item for every provenance region, including across pages. The corrected v2 adapter slices the original text by each validated source character span and retains invalid associations as unresolved. The partial v1 observations remain locally under `artifacts/spike2/comparison-v1`, with an interruption receipt; they are excluded from final accuracy claims. PDF bytes, schemas, truth and the common scorer did not change.

## What changed

The baseline reads text and matches labels and table columns. The new spike first uses Docling to recover page layout and table cells, then asks a local NuExtract 2B model to map their meaning to the caller's fields. It supports typed and nested fields and preserves the physical identity of repeated line items. The returned data remains an unapproved candidate with source evidence, missing values and unknown confidence.

Two sequential CPU containers keep the parser and language model separate. Neither has an external network interface or a published port. A local host coordinator passes read-only files between them and enforces one ten-minute deadline. This is a runnable batch experiment; the baseline web demo remains unchanged.

## Comparison protocol

- All 24 originals and ten controlled variants use their exact frozen PDF bytes, schemas and truth. Whole packets run as before; annotated target-page information is not supplied to extraction. Packet scores therefore include unresolved document selection and conflicting facts, not just OCR/field recognition. The variants reuse four originals and are not independent new samples. This is development data already observed in earlier work, not a holdout.
- `docling-nuextract-full-v2` fixes Docling 2.156.0, English Tesseract, Heron/TableFormer, NuExtract 2B Q8, the pinned CPU llama.cpp engine, prompts and projection code. The report records asset, source, image, schema, truth and PDF hashes. Source inventories inside the images must match the recorded checkout before the run starts. Image IDs identify the actual run; the base image is digest-pinned, but system-package setup inputs are not fully pinned, so a future fresh build is a new measurement, not a guaranteed byte-identical environment.
- Each document gets four CPUs, 6 GiB, at most 16 generation calls and a shared 600-second limit. The context limit is 8,192 tokens, reserving 2,048 for output. Cold containers/model startup, parser work and inference are included; OS disk caches are not reset. Failed and timed-out documents receive no successful candidate and stay in every relevant denominator. No automatic retry or truncation repair is applied.
- The baseline side uses the original label/table predictions, not new inference or a full-document GLiNER2 run. The separate historical GLiNER2 experiment covered only 61 header fields and is not interchangeable with this full-document comparison. `bench/baseline-observations-v1.json` preserves their exact candidates without full page text and records hashes of the original local result files. The runner rechecks their old metrics against the unchanged published baseline reports before applying the common scorer.
- The old published original-baseline precision was 33.2%; the common scalar-only scorer reports 33.8% for the same 77 correct values because four empty-container artifacts no longer count as returned fields. No predictions or factual labels changed.
- `nonnull-ordered-v1` counts non-null scalar predictions. Nulls are abstentions; empty containers are not scalar answers. Precision is correct returned values divided by all returned values, including extras. Recall is correct values divided by all requested values. Rows must match the expected position exactly: no fuzzy matching or reordering to improve scores. Duplicate physical rows remain distinct.
- The primary new result is evidence-grounded `data`. A separate `typed_proposals` view scores schema-normalized values with recognized physical row identities before evidence filtering. It excludes invalid values/unknown row identities, so it is **not raw model precision**. Rejected row counts and complete raw responses are retained separately. All approval payloads and calibrated probabilities stay null.
- Historical baseline timings came from native Windows execution. New timings come from cold Linux containers with a different deadline and resource boundary. They describe operational cost; they cannot establish a controlled speedup or slowdown.

## Reproduce

Read the [spike runbook](../spikes/layout-semantic/README.md) for dependency/model setup and image builds. Public PDF acquisition is a separate setup operation; it does not run inside document processing. From the current monorepo, `uv run --project spikes/baseline --extra gliner python -m bench.fetch` retrieves originals and refuses changed bytes. Dynamic or withdrawn source URLs can require an authorized preserved copy. The [historical reproduction notes](public-benchmark.md#reproduce) explain acquisition limits and derivative generation. Existing frozen files and reports must not be regenerated to fit predictions.

Exact variant bytes matter: PDF regeneration can change timestamps/document IDs even when the pages look identical. This machine has a local, ignored snapshot of all 34 PDFs at `artifacts/spike2/frozen-corpus-v1.zip` (46,206,457 bytes; SHA-256 `be04d5ace1e2458b7205672e61d711326df00f0c31748e41fb85a6c1855ce26b`). It was not uploaded to GitHub. A fresh checkout needs an authorized copy of those exact bytes to reproduce this experiment. Recreated derivatives require a separately versioned manifest and comparison.

To restore that snapshot locally without overwriting differing files, run this Python snippet from repository root. It verifies the archive and each PDF and writes only the frozen PDF paths:

```python
import hashlib
import json
import zipfile
from pathlib import Path

root = Path.cwd().resolve()
archive = root / "artifacts/spike2/frozen-corpus-v1.zip"
assert hashlib.sha256(archive.read_bytes()).hexdigest() == (
    "be04d5ace1e2458b7205672e61d711326df00f0c31748e41fb85a6c1855ce26b"
)
expected = {
    case["file"]: case["sha256"]
    for name in ("frozen", "variants-v2-frozen")
    for case in json.loads((root / f"bench/{name}.json").read_text())["cases"]
}
asset_root = (root / "artifacts/public-pdfs").resolve()
assert asset_root.is_relative_to(root)
with zipfile.ZipFile(archive) as bundle:
    for name, checksum in expected.items():
        target = (root / name).resolve()
        assert target.is_relative_to(asset_root)
        content = bundle.read(name)
        assert hashlib.sha256(content).hexdigest() == checksum
        if target.exists():
            assert hashlib.sha256(target.read_bytes()).hexdigest() == checksum
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(content)
print("34 frozen PDFs verified and ready")
```

```powershell
uv run --project spikes/layout-semantic python -m spike2.benchmark --out artifacts/spike2/my-comparison
```

The frozen full report used runtime sources at commit `387771f`, before the subsequent stdout transport correction. Current `main` includes that correction, so a new run is a new observation with its own source/image hashes; do not relabel it as the historical report. The published v2 JSON is byte-preserved with SHA-256 `7b1bf127e649af6bd9b16d8167ff27e6144e580bd3c61ee325a63a1948d8c4cd`. Its original local report has the same hash.

Choose a fresh directory. The runner writes a partial `report.json` after each case and marks it complete only after all 34 attempts. Each case retains the exact schema, parser/model stdout, stderr, run receipts and final candidate. These local artifacts may contain document content and must remain outside source control for sensitive workloads.

## Development observations before freezing

The first full fictional invoice prompt returned the five header values correctly but repeated its generated list of rows until the 2,048-token output limit. That incomplete response was withheld. A revised template uses the actual physical row IDs as fixed object keys, then restores source order in the returned array. It produced all 20 requested values correctly before evidence filtering. Exact column-header matching and stricter numeric-token boundaries removed two evidence ambiguities; the pre-freeze fictional invoice candidate matched all 20 values, including three complete rows, in 92.5 seconds. After the provenance correction, the same exact result was verified in 89.3 seconds. These are seen-fixture engineering checks, not generalization evidence.

The independent review corrected stale-image attribution, omitted parent-object meanings, row-only page status and overlapping source evidence assigned to competing fields. Regression tests cover those cases. Confidence calibration, packet selection, reliable split-row reconstruction, broader OCR languages, Paddle/Qwen challenger comparisons, unseen supplier testing and an interactive review service remain future work.

## Failure analysis

The [diagnostic notes](benchmarks/layout-semantic-v2-analysis.md) trace concrete failures to OCR characters, fragmented input, wrong source IDs, table selection, packet reconciliation and runtime transport. They also preserve successes and regressions. A single classifier or larger model has not been shown to solve these distinct problems.
