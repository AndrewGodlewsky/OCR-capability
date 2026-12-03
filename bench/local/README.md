# Private shipment regression evaluation

Two private fixtures preserve the owner's PDFs, original schemas, reference answers and saved NuExtract3 results. Each is an **observed regression case from one shipment**, not a supplier holdout or confidence calibration dataset.

| Case | Documents | Baseline schema profile | Descriptor |
|---|---:|---|---|
| `shipment-v1` (default) | 3 | `field-confidence-adapted` | [Frozen identity](shipment-v1.json) |
| `shipment-02-v1` | 4 | `field-confidence-partitioned` | [Frozen identity](shipment-02-v1.json) |

Only the descriptor, scorer and instructions are committed. The actual documents, schemas, answers, values, baseline results and archive stay under ignored `artifacts/local-evals/`. Do not publish these files or add their contents to CI logs. On another machine, obtain the fixture through an authorized local transfer; there is no download fallback.

## Frozen local files

- `artifacts/local-evals/shipment-v1/inputs/`: original PDFs, copied independently of Downloads.
- `schema.json` and `reference.json`: unchanged original combined schema and owner-provided answers.
- `adapters/field-confidence/`: exact adapted per-document schemas used for the prior run.
- `baseline/field-confidence-v2/`: saved proposals, source-checked output, full worker results, runtime provenance, original grade and adaptation record.
- `manifest.json`: every frozen file's SHA-256 and document/group identities. Its own hash is pinned in [the committed descriptor](shipment-v1.json).
- `artifacts/local-evals/shipment-v1.zip`: self-contained local backup; its hash is also pinned in the descriptor.

Never overwrite this fixture or relabel its baseline as a new inference run. A reference correction needs a new fixture version and a documented reason. The reference is owner-provided; it was not independently adjudicated against the PDFs.

## Verify before use

From repository root:

```sh
python scripts/local_eval.py verify
python scripts/local_eval.py verify --case shipment-02-v1
```

All frozen bytes must match. Missing private data is an explicit failure, not a skipped inference pass. A restored fixture can be checked with `--case shipment-02-v1 --fixture path/to/shipment-02-v1` (omit `--case` for the first fixture). Selecting a case always selects its committed manifest hash; a fixture override cannot silently switch reference answers.

## Run a future spike

Keep that spike's normal offline inference boundary. Supply each PDF with its corresponding original-schema section or explicitly documented adapter. **Never mount the whole fixture into a model worker:** that would expose the reference answers and prior predictions. Mount only the selected PDF and extraction schema. The generic scoring tool invokes no model and performs no network calls.

Save fresh outputs outside the fixture. Combine predictions under these original root keys:

```json
{
  "packing_list": {},
  "shipping_invoice": {},
  "customs_cbp_7501_entry_summary": {}
}
```

Replace each object with that document's predicted fields. Keep failed documents as empty objects and retain failure diagnostics in the run provenance. Missing document results are still scored against all expected values. Preserve array order and repeated rows. Do not manually repair the saved predictions before grading.

Create a provenance JSON object recording source revision/hashes, model and image identity, hardware, inference configuration, schema adaptation, latency and failures. The scorer preserves this object and its hash but cannot independently attest to a future caller's metadata. Choose `original`, `field-confidence-adapted`, or `field-confidence-partitioned` explicitly; a new adapter needs a documented profile before claiming a comparable run.

```sh
python scripts/local_eval.py score --predictions artifacts/my-spike/run-01/combined.proposed.json --source-checked artifacts/my-spike/run-01/combined.source_checked.json --provenance artifacts/my-spike/run-01/provenance.json --experiment my-spike-run-01 --schema-profile original --out artifacts/local-evals/runs/my-spike-run-01
```

`--source-checked` is optional. The output directory must be new. `report.json` contains input/scorer/provenance hashes, every case, full denominators, scalar/numeric/ordered-row metrics and expected-versus-actual mismatches. It can contain sensitive values; keep it local. Schema validation remains a separate check from reference-value scoring.

## Replay the saved baseline without inference

```sh
python scripts/local_eval.py score --predictions artifacts/local-evals/shipment-v1/baseline/field-confidence-v2/combined.proposed.json --source-checked artifacts/local-evals/shipment-v1/baseline/field-confidence-v2/combined.source_checked.json --provenance artifacts/local-evals/shipment-v1/baseline/field-confidence-v2/test-report.json --experiment field-confidence-saved-replay --schema-profile field-confidence-adapted --out artifacts/local-evals/runs/baseline-replay
```

The original schema was not directly admitted by that spike: local references were expanded, array bounds added, and unsupported assertions deferred to original-schema validation. Preserve that distinction in comparisons.

## Second shipment

`artifacts/local-evals/shipment-02-v1` has the same fixture layout, with its own `manifest.json`, inputs, reference, adapters and `baseline/field-confidence-v2` directory. The sibling `shipment-02-v1.zip` is its local backup. The original first fixture remains unchanged.

The second combined output uses `packing_list`, `commercial_invoice`, `sea_waybill`, and `customs_entry_7501` as root keys. Its reference answers arrived after the initial predictions were frozen. The baseline invoice schema used two passes (99+12 scalar definitions), and customs used two (98+18), staying within the existing 100-field extraction limit. Their merged results were jointly source-checked. Preserve all six extraction-pass results, schema partitions, joint-verification results and pre-grading hashes when comparing this profile with another spike.

```sh
python scripts/local_eval.py score --case shipment-02-v1 --predictions artifacts/local-evals/shipment-02-v1/baseline/field-confidence-v2/combined.proposed.json --source-checked artifacts/local-evals/shipment-02-v1/baseline/field-confidence-v2/combined.source_checked.json --provenance artifacts/local-evals/shipment-02-v1/baseline/field-confidence-v2/test-report.json --experiment shipment-02-baseline-replay --schema-profile field-confidence-partitioned --out artifacts/local-evals/runs/shipment-02-baseline-replay
```

For a new spike, replace the prediction/provenance paths, experiment ID, schema profile and output directory; keep `--case shipment-02-v1`. Case identity and metric definitions remain fixed. Do not pool the two shipments and claim seven independent supplier groups.

## Scoring contract: local-exact-v1

Strings, booleans, paths and row order match strictly; numerically equal integers/floats match. Correct explicit nulls count toward exact-field accuracy; missing keys never count as null matches. Precision counts non-null predictions, including erroneous values where the reference is null. Non-null recovery excludes reference nulls from its denominator. Extra non-null values cost precision, failed cases stay in denominators, and zero returned values yield undefined precision.

The report also records the historical non-null scorer's expected-field denominator, which includes reference nulls without crediting returned nulls. This permits the original comparison to be reconstructed without silently changing its convention. Whole-document and whole-array exactness remain separate from scalar accuracy.

Shared CI tests use tiny invented fixtures to check scoring, duplicate-row order, missing-case denominators, path containment, and changed-byte rejection. CI does not possess or run the private shipment PDFs. The shared scorer reproduced the saved private grading exactly during fixture admission; it does not improve the extraction or establish production confidence.
