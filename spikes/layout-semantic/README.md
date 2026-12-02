# Layout and semantic extraction

Status: **full-schema batch extraction implemented; all 34 comparison cases attempted**. The runnable path supports typed fields, nested objects and ordered line items. The registry remains `planned` because the uniform model-backed CI commands and broader experiment gates are not registered. A separate foundation CI job tests the implementation.

Read the [recommendation](../../docs/next-spike.md), [design](../../docs/superpowers/specs/2026-12-02-layout-semantic-spike-design.md), [task plan](../../docs/superpowers/plans/2026-12-02-layout-semantic-spike.md) and [implementation report](../../docs/spike2-first-build.md). Track implementation in [issue 7](https://github.com/AndrewGodlewsky/OCR-capability/issues/7).

The runnable path is PDF → Docling layout/OCR → NuExtract 2B → grounded candidates. It accepts the bounded [schema contract](VENDORED.md): caller-defined names/descriptions, nested objects, strings/numbers/integers/booleans and arrays of flat objects. A PDF can contain 1–50 pages. Each generation has at most 6,144 input tokens and 2,048 output tokens, with at most 16 calls and a shared 600-second document deadline. Context is split at whole elements/rows and field groups; oversized indivisible inputs and truncated outputs stay unresolved. Example JSON templates, image input and packet selection are not implemented in this batch interface. Every output has `payload: null`, unknown confidence and review-required status.

Docling retains page text, element/cell IDs, table geometry and original PDF crop/rotation metadata. Its lower-level source cells identify native/OCR origin, but links from exported table/text items back to those cells remain unresolved. Evidence offsets refer to each canonical page in `parser/stdout.json`, not PDF bytes. Text fragments use validated original Docling character spans; invalid or missing provenance stays unresolved and cannot become evidence. Physical row IDs preserve duplicate items and source order. Exact caller-label/column-header matches narrow row evidence; ambiguous quotes and overlapping evidence assigned to different fields are withheld. Missing tables, split rows, cross-page continuation and business-role accuracy remain explicit limitations. Evidence does not certify OCR correctness or document completeness.

## Run from the repository root

Python 3.12, uv and Docker Desktop with Linux containers are required. Setup downloads public packages and approximately 3.4 GB of selected Docling/NuExtract assets. Qwen adds approximately 2.65 GB only if explicitly provisioned. Runtime commands do not download assets.

```powershell
uv sync --project spikes/layout-semantic --frozen
uv run --project spikes/layout-semantic python -m spike2.provision --manifest spikes/layout-semantic/trusted-assets.json --root models/spike2 --provider docling
uv run --project spikes/layout-semantic python -m spike2.provision --manifest spikes/layout-semantic/trusted-assets.json --root models/spike2 --provider nuextract
docker build -f spikes/layout-semantic/Dockerfile --target docling -t docjson-layout-docling:dev .
docker build -f spikes/layout-semantic/Dockerfile --target semantic -t docjson-layout-semantic:dev .
uv run --project spikes/layout-semantic python -m spike2.cli examples/pdfs/invoice-native.pdf examples/schemas/invoice.json --out artifacts/spike2/my-first-run
```

Choose a new output directory each time. `result.json` holds caller-shaped `data`, per-field evidence/alternatives, complete raw model responses, page/row coverage and provenance. `proposal_data` contains normalized proposals before evidence filtering, after valid-value and physical-row checks; it is not a raw-model accuracy measure. Rejected unknown/duplicate/malformed row counts remain explicit. `probability_correct` and `score` are null: this model path supplies no calibrated field confidence. `parser/` and `semantic/` retain observations and container receipts, including failures. These can contain document data; keep sensitive results outside Git. Use fictional/public documents for evaluation.

## Compare with the historical baseline

Use the [comparison protocol and results](../../docs/spike2-comparison.md). Provision the exact public PDF bytes using the existing explicit setup commands there, then run:

```powershell
uv run --project spikes/layout-semantic python -m spike2.benchmark --out artifacts/spike2/my-comparison
```

The runner verifies all 24 original and ten variant PDFs, their frozen schemas/truth, the archived historical candidates, and source hashes inside both immutable images. It refuses stale images and existing output directories. All 34 cases run sequentially, including long packets; timeouts/failures remain in the denominator. A checkpoint report is saved after every case. The baseline side re-scores preserved historical outputs; it does not run a new baseline model. The completed v2 comparison predates a parser JSON-channel correction; the two affected cases are retested separately without changing its aggregate. Historical native-Windows timings and fresh Linux-container timings are not a controlled speed comparison.

The coordinator runs separate, sequential containers with no network interface except loopback, no published ports, read-only inputs/models/root filesystem, UID 10001, no capabilities, four CPUs, bounded processes/tmpfs, no swap/core dumps and a shared 600-second processing deadline. Default memory is 6 GiB; `--memory 4g` measures the smaller profile separately. `16g` is an exploratory ceiling, not a measured requirement. The model endpoint is fixed at unpublished `127.0.0.1:18081` inside its isolated namespace. There is no web UI/API in this increment; root Compose still runs baseline.

## Verify

```powershell
uv run --project spikes/layout-semantic pytest spikes/layout-semantic/tests -m "not integration" -q
uv run --project spikes/layout-semantic ruff check spikes/layout-semantic
uv run --project spikes/layout-semantic ruff format --check spikes/layout-semantic
docker build -f spikes/layout-semantic/Dockerfile --target test -t docjson-layout-test .
docker run --rm --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=536870912,mode=1777 --cap-drop ALL --security-opt no-new-privileges:true --memory 4g --memory-swap 4g --cpus 4 docjson-layout-test
uv run --project spikes/layout-semantic pytest spikes/layout-semantic/tests -m integration -q
```

Integration tests require the locally built `docjson-layout-docling:dev` image. They check the boundary, real descendant cleanup, output limits and an expired deadline. They do not download weights or run model inference. Real smoke/audit observations and remaining gates belong in the [implementation report](../../docs/spike2-first-build.md). [Vendored admission contract](VENDORED.md). [Model provenance evidence](../../docs/research/spike2-asset-admission.md). [Monorepo conventions](../../docs/monorepo.md).

## Repeat the fictional native-call audit

Build targets `docling-audit` and `semantic-audit`, tagging them `docjson-layout-docling-audit:dev` and `docjson-layout-semantic-audit:dev`. Run the example above first to obtain its parser record. From the repository root, run this Python snippet with `uv run --project spikes/layout-semantic python` (or save it in an ignored local script). Use fresh output directories.

```python
import json
from pathlib import Path
from spike2.cli import image_id
from spike2.container_runtime import run_container

models = Path("models/spike2")
run_container(
    image_id("docjson-layout-docling-audit:dev"),
    [(models, "/models"), (Path("examples/pdfs/invoice-mixed.pdf"), "/input.pdf")],
    json.dumps({"provider": "docling", "input": "/input.pdf"}),
    Path("artifacts/spike2/audit-parser"),
    memory="4g",
)
run_container(
    image_id("docjson-layout-semantic-audit:dev"),
    [
        (models, "/models"),
        (Path("artifacts/spike2/my-first-run/parser/stdout.json"), "/document.json"),
        (Path("examples/schemas/invoice.json"), "/schema.json"),
    ],
    "",
    Path("artifacts/spike2/audit-semantic"),
    memory="4g",
)
```

Inspect both `run.json` and `stdout.json`: require completed workload, confirmed cleanup, zero forbidden initiations, only loopback interfaces and a blocked external probe. The audit exits nonzero for failed workloads, forbidden calls or a successful probe. The initial receipts cover different fictional parser fixtures as recorded in the report; do not replace those historical observations with a rerun. Raw traces stay ephemeral in the container; diagnostics/results remain local. This does not certify untested workload paths.
