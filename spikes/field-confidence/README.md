# Field-confidence spike

This independent batch experiment combines NuExtract3, printed-source checks, and a small local correctness classifier. It preserves the previous two spikes and their frozen truth. The [design](../../docs/superpowers/specs/2026-12-03-field-confidence-spike.md) and [execution ledger](../../docs/superpowers/plans/2026-12-03-field-confidence-spike.md) distinguish completed checks from pending measurements.

GPU target: RTX 5080, 16 GB, CUDA compute capability 12.0. The build is specialized for that GPU; another GPU needs an explicit build/validation change. A separate CPU engine needs no GPU device. Both use NuExtract3 Q8 plus the publisher's BF16 vision projector. This is a review-required spike, not an enterprise service or automatic approval API.

## Setup

From repository root, with Python 3.12, uv 0.13.6 and local Linux Docker:

```sh
uv sync --project spikes/field-confidence --frozen
uv run --project spikes/field-confidence python -m spike3.provision --out models/spike3
docker build -f spikes/field-confidence/Dockerfile --target gpu -t docjson-confidence:dev .
docker build -f spikes/field-confidence/Dockerfile --target cpu -t docjson-confidence-cpu:dev .
```

Setup downloads pinned public assets and build dependencies. Document processing never downloads models. GPU use also requires a working local NVIDIA container runtime. The CPU target uses a CUDA-derived base image for build consistency but its engine is compiled without CUDA and exposes no GPU device.

On Windows, optionally stage verified public weights onto Docker's local filesystem to avoid repeated cross-filesystem loading. This creates a **new** volume; existing volumes are preserved:

```sh
uv run --project spikes/field-confidence python -m spike3.stage_models --volume docjson-spike3-models-v1
```

Extraction mounts this volume read-only and verifies every asset hash on every job. Omit `--model-volume` below to use the host `models/spike3` directory instead. The volume contains public model assets, never input PDFs.

## Extract a document

```sh
uv run --project spikes/field-confidence python -m spike3.cli document.pdf schema.json --out artifacts/spike3/my-first-run --model-volume docjson-spike3-models-v1
```

Every output directory must be fresh. Add `--cpu` for the separately built CPU engine, or `--reread` for at most four field-specific scalar rereads. Re-reading table cells is excluded until reliable physical-row association exists. The CLI resolves an immutable local image, refuses remote Docker endpoints, then launches a fresh no-network container. Do not run `spike3.worker` directly on sensitive documents or publish its internal model port. See the [privacy boundary](../../docs/security/spike3-privacy.md).

The admitted input is a bounded JSON Schema: objects with `additionalProperties: false`, scalar values, nested objects to depth five, and arrays of flat objects with explicit `maxItems` up to 1000. Arbitrary JSON Schema and example-JSON conversion are not implemented by this spike. Titles and descriptions help explain caller-defined names. Unsupported assertions/references fail before extraction. PDF admission is 25 MiB, one to 64 pages and ten megapixels per rendered page.

`result.json` contains:

- `proposal_data`: typed, schema-checked proposals, with constraint failures reported separately. It can still contain unsupported or wrong facts.
- `data`: source-matched values; missing, ambiguous and conflicting values are null. Physical array rows remain ordered and distinct.
- `fields`: escaped JSON Pointer paths with candidate values, printed-source spans/boxes, verification features and confidence applicability.
- `page_coverage`, `completeness`, rejection/constraint issues and timings. Processing every page does not prove every business field or row was found.
- `payload: null` and a review outcome. Nothing is approved automatically.

Source boxes are normalized to the rendered page, top-left origin. Temporary page-image paths in diagnostics disappear with the container; retain the original PDF to display evidence later. Output files and logs can contain sensitive content. Their retention, access control and encryption are the caller's responsibility.

An optional fitted JSON confidence artifact can be supplied with `--confidence-artifact path.json`. The default domain is unknown and yields unavailable confidence. `--confidence-domain fictional-v1` explicitly selects the synthetic experimental domain. Matching image, runtime, assets and features are required. `experimental_probability` is labeled separately; `probability` remains null because production calibration is not established. A GPU-fitted artifact does not silently apply to a different CPU runtime or reread configuration.

## Reproduce the experiment

Restore the exact preassigned 48-document fictional corpus into a fresh directory:

```sh
python scripts/materialize_field_confidence.py --out artifacts/spike3/fictional-v1
```

Every byte is checked against [the frozen fictional manifest](../../bench/field-confidence/fictional-v1.json). The retained generator can create new experiments, but Linux regenerated raster variants differ from the original Windows bytes; use the archive for exact replay. The 12 layout groups are split before inference into six training, three calibration and three test groups. Related scans stay together. This is a generator holdout, not a representative supplier holdout.

```sh
uv run --project spikes/field-confidence python -m spike3.benchmark --out artifacts/spike3/public-a-v2 --model-volume docjson-spike3-models-v1
uv run --project spikes/field-confidence python -m spike3.benchmark --corpus artifacts/spike3/fictional-v1 --out artifacts/spike3/fictional-a-v2 --model-volume docjson-spike3-models-v1
uv run --project spikes/field-confidence python -m spike3.benchmark --reread --out artifacts/spike3/public-c-v2 --model-volume docjson-spike3-models-v1
uv run --project spikes/field-confidence python -m spike3.confidence_report --synthetic artifacts/spike3/fictional-a-v2 --public artifacts/spike3/public-a-v2 --out artifacts/spike3/confidence-v2
```

The public commands require the unchanged locally acquired PDFs referenced by `bench/frozen.json` and `bench/variants-v2-frozen.json`. They verify PDF/schema/truth hashes and the image's source inventory. Never modify truth to match output. The last command is an evaluation tool for fictional/public observations; sensitive training data needs the same contained execution boundary as inference. Reports retain failures and count nulls as abstentions with the existing ordered scorer. Confidence filtering cannot remove a failed case from the denominator. A one-class or undersized fit reports unavailable calibration instead of inventing probabilities.

## Checks and handoff

```sh
uv run --project spikes/field-confidence pytest spikes/field-confidence/tests -q
uv run --project spikes/field-confidence ruff check spikes/field-confidence
uv run --project spikes/field-confidence ruff format --check spikes/field-confidence
docker build -f spikes/field-confidence/Dockerfile --target test -t docjson-confidence-test .
docker run --rm --network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --tmpfs /tmp:rw,noexec,nosuid,size=536870912,mode=1777 --memory 4g --memory-swap 4g --cpus 4 --pids-limit 128 --entrypoint python docjson-confidence-test -m pytest -q -p no:cacheprovider
```

CI runs these model-free checks. Real model benchmarks and native-call audits require provisioned weights and are separate evidence. The registry remains `planned` until its uniform nine-operation interface is implemented, matching the second spike's convention; this does not substitute for the explicit runnable commands above. Keep each experiment's immutable source/runtime identity and preserve unsuccessful runs.

Reproduce native-call audits with generated fictional input, including real inference, scalar rereading, confidence artifact inference, deliberate missing assets and both logistic fitting stages:

```sh
uv run --project spikes/field-confidence python spikes/field-confidence/run_audits.py --out artifacts/spike3/audit-replay --model-volume docjson-spike3-models-v1
```

The classifier audit uses artificial balanced fixtures solely to exercise those code paths; it does not establish model accuracy or calibration. Add `--cpu` to audit the CPU engine instead.
