# Layout and semantic extraction

Status: **implementation started; limited scalar diagnostic runs locally**. This is the first build increment, not the completed comparison. The registry remains `planned` until the full evaluation and promotion gates exist. A separate foundation CI job tests this increment.

Read the [recommendation](../../docs/next-spike.md), [design](../../docs/superpowers/specs/2026-12-02-layout-semantic-spike-design.md), [task plan](../../docs/superpowers/plans/2026-12-02-layout-semantic-spike.md) and [implementation report](../../docs/spike2-first-build.md). Track implementation in [issue 7](https://github.com/AndrewGodlewsky/OCR-capability/issues/7).

The runnable path is PDF → Docling layout/OCR → NuExtract 2B → source-matched string fields. It accepts **one page and at most 25 top-level string fields**, including caller-defined names/descriptions. The schema admission snapshot rejects unsupported assertions and references. Nested objects, arrays, numeric extraction, example templates, packet selection and complete row recovery are pending. Unsupported requests fail explicitly. Every output has `payload: null`, unknown confidence and review-required status.

Docling exports page text, element IDs and unmerged cells where detected. This adapter does not certify coverage or distinguish native/OCR origin. Identical repeated text retains distinct source IDs; scalar projection leaves multiple matching spans unresolved. Evidence offsets refer to the returned single-page `canonical_text`, not PDF bytes. A unique text match does not prove the correct business role.

## Run from the repository root

Python 3.12, uv and Docker Desktop with Linux containers are required. Setup downloads public packages and approximately 3.4 GB of selected Docling/NuExtract assets. Qwen adds approximately 2.65 GB only if explicitly provisioned. Runtime commands do not download assets.

```powershell
uv sync --project spikes/layout-semantic --frozen
uv run --project spikes/layout-semantic python -m spike2.provision --manifest spikes/layout-semantic/trusted-assets.json --root models/spike2 --provider docling
uv run --project spikes/layout-semantic python -m spike2.provision --manifest spikes/layout-semantic/trusted-assets.json --root models/spike2 --provider nuextract
docker build -f spikes/layout-semantic/Dockerfile --target docling -t docjson-layout-docling:dev .
docker build -f spikes/layout-semantic/Dockerfile --target semantic -t docjson-layout-semantic:dev .
uv run --project spikes/layout-semantic python -m spike2.cli examples/pdfs/invoice-native.pdf spikes/layout-semantic/examples/invoice-scalars.schema.json --out artifacts/spike2/my-first-run
```

Choose a new output directory each time. `result.json` holds caller-shaped data, per-field evidence/alternatives, the raw model response and provenance. `parser/` and `semantic/` retain observations and container receipts, including failures. These can contain document data; keep sensitive results outside Git. Use fictional/public documents for this initial build.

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
        (Path("spikes/layout-semantic/examples/invoice-scalars.schema.json"), "/schema.json"),
    ],
    "",
    Path("artifacts/spike2/audit-semantic"),
    memory="4g",
)
```

Inspect both `run.json` and `stdout.json`: require completed workload, confirmed cleanup, zero forbidden initiations, only loopback interfaces and a blocked external probe. The audit exits nonzero for failed workloads, forbidden calls or a successful probe. The initial receipts cover different fictional parser fixtures as recorded in the report; do not replace those historical observations with a rerun. Raw traces stay ephemeral in the container; diagnostics/results remain local. This does not certify untested workload paths.
