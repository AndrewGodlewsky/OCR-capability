# Self-hosted document extraction experiments

A monorepo for independently built and tested PDF-to-JSON spikes. [Spike catalogue](spikes/README.md) and [monorepo guide](docs/monorepo.md).

- **[Baseline](spikes/baseline/README.md): implemented.** The existing local service and measured results described below.
- **[Layout + semantic extraction](spikes/layout-semantic/README.md): full-schema batch implemented.** Local typed/nested fields and ordered line items, with [the frozen comparison](docs/spike2-comparison.md) tracked separately from pilot readiness.
- **[Field confidence](spikes/field-confidence/README.md): independent NuExtract3 batch experiment.** Optional local GPU, independent source checks, a correctness-classifier experiment and bounded scalar rereading. Its CLI and comparison remain separate from the baseline demo below.

Each implemented spike owns its dependency lock, source, tests and Dockerfile. CI discovers runnable spikes from their manifests. The root Docker command still launches the baseline.

Upload a PDF and a JSON Schema; get a JSON result with source evidence. Runs locally on CPU, including OCR. No Azure account, hosted inference, or GPU is required.

**This is a working spike, not an enterprise-ready product.** Native PDFs with explicit labels and regular tables can produce accepted payloads. Scanned/mixed documents produce review candidates because the experiment found high-scoring OCR mistakes. GLiNER2 is a separate local experiment; it does not silently override the baseline.

**Newest completed experiment:** NuExtract3 proposes 471/486 correct original values (18/24 exact documents), while source checks retain 272/486. Scalar rereading regressed five values. Confidence fitting correctly remained unavailable because fictional training/calibration produced no errors. [Third-spike results](docs/spike3-comparison.md), [runbook](spikes/field-confidence/README.md), and [management slides](docs/presentation/confidence.html). This is a separate local batch CLI; the demo below still runs baseline.

**Previous completed comparison:** On the same 24 originals, the layout/semantic spike recovered 153/486 values versus baseline 77/486, but neither produced a fully correct document. The ten correlated variants improved from 20/199 to 47/199. [Full results and limitations](docs/spike2-comparison.md).

**Historical baseline benchmark:** 24 originals plus 10 controlled variants exposed major layout/table gaps. No original produced a complete correct candidate. See the [feasibility findings](docs/public-benchmark.md) and [management brief](docs/management-brief.md).

## Try it

Install/start Docker, then from this repository:

```sh
docker compose up --build -d
```

Open **http://localhost:8000** in your browser. Select **Invoice → Digital PDF → Load example → Extract document**. Then try **Scanned PDF** to see the review outcome. The page shows JSON, issues, recognized text, and evidence for each field. Download the full result or an accepted payload.

The service binds to loopback and uses a read-only container. Build/setup downloads dependencies; runtime Compose installs a kernel firewall before loading application code, then drops all privileges. New outbound connections, including DNS, are blocked; local API responses remain allowed. Allow 4 GB RAM and 4 CPU cores. These are spike resource limits, not production sizing guarantees. Read the [privacy audit and operating boundaries](docs/security/privacy-audit.md) before sensitive testing; native Python, browser extensions, host telemetry and synchronized output folders are separate risks.

```sh
docker compose logs --tail 30
docker compose down
```

## Try caller-shaped best-effort results

Select **Best effort with field scores** on the upload page. Supply a JSON Schema or choose **Example JSON template**. PDFs and single PNG/JPEG images are supported. The response preserves your requested fields and adds separate scores, alternatives and evidence. Missing values are null; table completeness remains unverified.

For local model scores, provision weights and start the optional profile:

```sh
uv run --project spikes/baseline --extra gliner python scripts/download_model.py
docker compose -f compose.yaml -f compose.model.yaml up --build -d
```

Then check **Include local model suggestions**. Without model inference, valid baseline values remain available with unknown numerical confidence. Scores are uncalibrated: `0.99` does not mean 99% correctness. See [contract, client thresholds and examples](docs/best-effort.md).

## Run without Docker

Install [uv](https://docs.astral.sh/uv/), then:

```sh
uv sync --project spikes/baseline --frozen --python 3.12
uv run --project spikes/baseline docjson serve
uv run --project spikes/baseline docjson extract --pdf examples/pdfs/invoice-native.pdf --schema examples/schemas/invoice.json --out artifacts/result.json --payload-out artifacts/payload.json
```

CLI exit codes: `0` accepted, `2` needs review, `1` failed. `--out` writes the full extraction result. `--payload-out` writes only accepted JSON; on review it does not change an existing file at that path. Always check the exit code or use a fresh output path.

## Reading guide

| Audience | Start here |
|---|---|
| Senior management | [Comparison slides](docs/presentation/comparison.html), [new process diagram](docs/diagrams/07-layout-semantic.html), [baseline gallery](docs/diagrams/index.html), [plain-language brief](docs/management-brief.md) |
| Project owner | [Intent](intent.md), [decisions](decisions.md), [remaining work](docs/roadmap.md) |
| Developer / future agent | [AGENTS.md](AGENTS.md), [architecture](architecture.md), [API and schema](docs/api.md) |
| Evaluator | [Results and limitations](docs/evaluation.md), [examples](examples/manifest.json) |
| Operator | [Deployment](docs/deployment.md) |
| License reviewer | [Inventory](docs/licenses/README.md), [GLiNER2 assessment](docs/research/gliner2-assessment.md) |

The [next-spike recommendation](docs/next-spike.md) compares local layout parsers and semantic models, with source/license research and a gated implementation plan. It is proposed work, not a new measured result. The [enterprise design](docs/self-hosted-document-extraction-design.md) is the longer-term direction. The [spike plan and ledger](docs/superpowers/plans/2026-12-02-working-spike.md) track the current delivery. Proposed features are not implemented features.

## Tests and evaluation

```sh
uv run --project spikes/baseline pytest spikes/baseline/tests -m "not model" -q
python scripts/spikes.py run baseline lint
python scripts/spikes.py run baseline format
node --test scripts/test_ui.mjs
uv run --project spikes/baseline python -m evals.run
docker build -f spikes/baseline/Dockerfile --target test -t docjson-test .
docker run --rm --network none --memory 4g --cpus 4 docjson-test
```

Synthetic examples and truth are committed. Regenerate with `uv run --project spikes/baseline python -m evals.generate`. Evaluation reports exact matches, candidate field accuracy, review outcomes and false acceptances. These templates are development fixtures, not a held-out production benchmark.

The Node check uses Node 20+ to exercise page state without browser automation; it is not a visual UI test. See [final verification](docs/verification.md) for exact results and review fixes.

## Optional local GLiNER2 experiment

```sh
uv sync --project spikes/baseline --frozen --extra gliner
uv run --project spikes/baseline --extra gliner python scripts/download_model.py
uv run --project spikes/baseline --extra gliner pytest spikes/baseline/tests -m model -q
uv run --project spikes/baseline --extra gliner docjson suggest --result artifacts/result.json --schema examples/schemas/invoice.json --out artifacts/suggestions.json
```

Setup downloads approximately 845 MB into ignored `models/`. Inference checks file hashes and uses local CPU weights. Suggestions include exact page text offsets and model scores, but always require review. Arrays use the separate table baseline. See [model findings](docs/evaluation.md).

Keep real customer documents, extracted payloads, credentials, and model weights out of Git. Private outputs belong in ignored `artifacts/` or controlled external storage.

## Local shipment regression test

Both owner-supplied shipments are frozen locally for future spike comparisons. Run `python scripts/local_eval.py verify` for the first or add `--case shipment-02-v1` for the second; see the [private evaluation instructions](bench/local/README.md) for inputs, baseline replay and grading new results. Private documents and labels are excluded from GitHub and CI.

## Azure alternative research

The [Azure Foundry assessment](docs/research/azure-foundry-feasibility.md) maps the latest spike to custom hosting and managed document services, including pricing and sensitive-data boundaries. This is research only; the implemented spikes remain local and no private documents were uploaded.

Open the [complete Azure HTML proposal and cost calculator](docs/azure/proposal.html) or the [20-slide management presentation](docs/azure/presentation.html). The [presenter guide](docs/azure/README.md) links setup, security, evaluation and pricing research, with explicit assumptions and remaining verification limits.
