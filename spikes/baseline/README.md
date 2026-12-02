# Baseline: local OCR, label/table rules and optional GLiNER2

Status: implemented, tested spike with known accuracy limits. Owns `src/docjson`, tests, deployment bootstrap, Dockerfile and the independent Python dependency lock here. [Current architecture](../../architecture.md), [results](../../docs/public-benchmark.md), [privacy boundary](../../docs/security/privacy-audit.md).

Run all commands from the **repository root**:

```sh
python scripts/spikes.py run baseline sync
python scripts/spikes.py run baseline test
python scripts/spikes.py run baseline build
python scripts/spikes.py run baseline test-offline
python scripts/spikes.py run baseline evaluate
docker compose up --build -d
```

`test` is the native non-model suite. `test-offline` runs the container suite, with the optional model test skipped. `evaluate` runs the synthetic corpus in that container without networking. `build` is the test image; Compose builds the interactive runtime. Commands are declared in [spike.json](spike.json).

For model work, retain the extra on every uv invocation:

```sh
uv sync --project spikes/baseline --frozen --extra gliner --python 3.12
uv run --project spikes/baseline --extra gliner python scripts/download_model.py
uv run --project spikes/baseline --extra gliner pytest spikes/baseline/tests -q
python scripts/spikes.py run baseline build-audit
uv run --project spikes/baseline --extra gliner python scripts/audit_privacy.py --model-dir models/gliner2-base-v1
```

Downloads are explicit setup. Native Windows execution has no enforced network boundary; sensitive workloads use the protected Docker profile. Existing root `models/`, `artifacts/`, `.env`, `examples/` and benchmark history stay in place. Root `evals/`, `scripts/download_model.py`, `scripts/inventory.py`, `scripts/test_ui.mjs` and `scripts/audit_privacy.py` are **baseline adapters**, not a generic backend API. Read [monorepo conventions](../../docs/monorepo.md) before adding a sibling.
