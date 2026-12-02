# Comparing the layout/semantic spike with the baseline

The full-schema extraction path is implemented. The frozen 34-case comparison is running; results will be published here after every original and variant has been attempted. The earlier one-page scalar checks are not the comparison.

## Interrupted first run

The first full-schema run (`docling-nuextract-full-v1`) was stopped after eight completed cases. Review found that the Docling adapter repeated an entire merged text item for every provenance region, including across pages. The corrected v2 adapter slices the original text by each validated source character span and retains invalid associations as unresolved. The partial v1 observations remain locally under `artifacts/spike2/comparison-v1`, with an interruption receipt; they are excluded from final accuracy claims. PDF bytes, schemas, truth and the common scorer did not change.

## What changed

The baseline reads text and matches labels and table columns. The new spike first uses Docling to recover page layout and table cells, then asks a local NuExtract 2B model to map their meaning to the caller's fields. It supports typed and nested fields and preserves the physical identity of repeated line items. The returned data remains an unapproved candidate with source evidence, missing values and unknown confidence.

Two sequential CPU containers keep the parser and language model separate. Neither has an external network interface or a published port. A local host coordinator passes read-only files between them and enforces one ten-minute deadline. This is a runnable batch experiment; the baseline web demo remains unchanged.

## Comparison protocol

- All 24 originals and ten controlled variants use their exact frozen PDF bytes, schemas and truth. Whole packets run as before; annotated target-page information is not supplied to extraction. Packet scores therefore include unresolved document selection and conflicting facts, not just OCR/field recognition. The variants reuse four originals and are not independent new samples. This is development data already observed in earlier work, not a holdout.
- `docling-nuextract-full-v2` fixes Docling 2.156.0, English Tesseract, Heron/TableFormer, NuExtract 2B Q8, the pinned CPU llama.cpp engine, prompts and projection code. The report records asset, source, image, schema, truth and PDF hashes. Source inventories inside the images must match the recorded checkout before the run starts. Image IDs identify the actual run; mutable base-image/system-package setup inputs mean a future fresh build is a new measurement, not a guaranteed byte-identical environment.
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

Choose a fresh directory. The runner writes a partial `report.json` after each case and marks it complete only after all 34 attempts. Each case retains the exact schema, parser/model stdout, stderr, run receipts and final candidate. These local artifacts may contain document content and must remain outside source control for sensitive workloads.

## Development observations before freezing

The first full fictional invoice prompt returned the five header values correctly but repeated its generated list of rows until the 2,048-token output limit. That incomplete response was withheld. A revised template uses the actual physical row IDs as fixed object keys, then restores source order in the returned array. It produced all 20 requested values correctly before evidence filtering. Exact column-header matching and stricter numeric-token boundaries removed two evidence ambiguities; the final fictional invoice candidate matched all 20 values, including three complete rows, in 92.5 seconds. These are seen-fixture engineering checks, not generalization evidence.

The independent review corrected stale-image attribution, omitted parent-object meanings, row-only page status and overlapping source evidence assigned to competing fields. Regression tests cover those cases. Confidence calibration, packet selection, reliable split-row reconstruction, broader OCR languages, Paddle/Qwen challenger comparisons, unseen supplier testing and an interactive review service remain future work.

## Diagnostic notes to carry into the final interpretation

In the corrected v2 run, `complex-filedone-scan` returned 11/36 correct values versus baseline 0/36. Five returned strings had the expected numeric portions but lacked the requested rupee symbol. The retained OCR cells include `=285.00` and `=1,920.00` where truth requires `₹285.00` and `₹1,920.00`. These remain exact-match errors; no currency normalization or truth change was added. This shows a reading-stage defect in addition to missing field/row information.

`complex-gvsu-import` demonstrates a different failure: five of seven typed proposals match truth, but zero values survive grounding. The model filled `source_id` with text such as `INVOICE # 6072`, `DATE: JUNE 12, 2023` and `OCEAN`, rather than the supplied structural IDs. Those references are invalid and are withheld. This is an evidence-linking failure alongside extraction errors; a larger OCR engine alone would not resolve it. The raw alternatives and parser record remain in the local run directory.

On `complex-parseur-stamped`, the corrected path returns 58/133 correct values versus baseline 11/133. It returns 14 candidate rows against 18 expected rows, with zero fully correct ordered rows. Its 61 correct typed proposals fall to 58 after evidence checks, while incorrect typed values fall from 41 to ten. Evidence filtering therefore removes errors and correct proposals; it is not proof that the remaining answers are right.

`complex-pitney-bilingual` finishes without a runtime error but returns zero correct values in either view after 452.7 seconds. Its one-page parser record contains 453 elements with a median text length of five characters. Eight generation calls evaluated 45,708 input tokens and predicted 764 tokens. This is an observed representation/context cost, not a matched optimization experiment. Grouping fragments into faithful reading units and reducing repeated prompt metadata deserve a controlled follow-up; a speedup is not established here.

`complex-kchain-trade` regresses from baseline 9/13 correct values to 5/13 grounded values (6/13 typed proposals), taking 98.9 seconds. The new model path is not uniformly better than simple label matching. Per-document wins/losses and equal-weight document recall accompany the aggregate field counts.

The 46-page `complex-epa-redacted` packet times out at 600.5 seconds and contributes 0/4 requested values. Parsing took 67.4 seconds with a reported 2.79 GiB cgroup peak; the model stage exhausted the remaining budget. Teardown was confirmed. Model calls/tokens/peak memory from the killed worker are unavailable, not zero. The hard-deadline path publishes no partial model candidate. This case combines packet selection, context cost and extraction; it is not evidence that the PDF reader could not read the packet.

`invoice-tcpdf` recovers both expected item rows correctly, but also turns five financial-summary rows into items: Net Total, VAT 19%, Grand Total, Prepaid and Due Amount. It therefore has 2/2 correct ordered rows, seven returned rows, and an inexact table. A table/row relevance stage is needed; correct row values alone do not establish a correct item list. Overall it returns 13/18 correct requested values versus baseline 5/18.
