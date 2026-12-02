# Baseline spike handoff

Commands and data/docs paths below are repository-root-relative. Source modules live in `spikes/baseline/src/docjson`; run all commands from repository root. Read the [monorepo conventions](../../docs/monorepo.md) and root handoff first.


Read `intent.md`, `decisions.md`, `architecture.md`, then `docs/superpowers/plans/2026-12-02-working-spike.md` for progress. This is a **spike**; the enterprise plan is future work, not the implemented contract.

## Working rules

- The owner requested commits and pushes to `main`. No force pushes or history rewrites. Check current instructions before publishing additional work.
- Record tradeoffs in `decisions.md`; keep `docs/management-brief.md` nontechnical and the roadmap/issues current.
- No hosted document/inference APIs. Downloads happen only during explicit setup/build. Runtime must work offline. GPU is optional future work.
- Sensitive workloads use the protected Docker profile: kernel egress denial must load before Python, then UID 10001/all capabilities dropped. Read `docs/security/privacy-audit.md`; offline flags alone are not containment. Keep local tokens in ignored `.env` and never print them.
- No browser/UI automation unless explicitly requested. HTTP tests are available. Record manual UI checks as unverified if not performed.
- Use Python 3.12 and `uv.lock`. `uv run` without `--extra gliner` may remove optional packages; retain the extra during model work.
- No generic agent frameworks, vector databases, or production persistence without demonstrated need.

## Invariants and code map

- `schema.py`: validate supported subset before parsing; reject unknown assertions/references. Never fetch references.
- `recognition.py`: PDF/OCR and geometry; PDFium calls stay inside child processes, never shared across threads.
- `extraction.py`: label/column association, normalization, evidence, original-schema validation.
- `pipeline.py`: common API/CLI orchestration. `worker.py`: subprocess lifecycle and timeout. Uploads/results are ephemeral.
- `privacy.py`: local Host/Origin, pre-parser authentication and response policies. `deploy/`: fail-closed firewall bootstrap. `trusted-model.json`: independent model trust anchor; provisioning must never rewrite it. Worker environments exclude server/cloud credentials.
- Every accepted scalar has evidence. Missing/conflicting/unknown values block publication. Defaults, constants, optionality and nullability do not authorize invention or unverified absence.
- All OCR/mixed results require review until calibration supports revisiting D007. Model suggestions never become accepted payloads.
- Repeated rows stay distinct and ordered; never merge by SKU/equal text. Uncertain layouts need review.
- Canonical page text is recognized text, not ground truth. Evidence offsets are half-open Unicode indices; boxes normalized top-left. OCR word boxes are approximations within text regions.
- UI displays document text through `textContent`, never raw HTML.

## Verification

```sh
uv sync --project spikes/baseline --frozen --python 3.12
uv run --project spikes/baseline pytest spikes/baseline/tests -m "not model" -q
python scripts/spikes.py run baseline lint
python scripts/spikes.py run baseline format
node --test scripts/test_ui.mjs
uv run --project spikes/baseline python -m evals.run
docker build -f spikes/baseline/Dockerfile --target test -t docjson-test .
docker run --rm --network none --memory 4g --cpus 4 docjson-test
docker compose up --build -d
```

Model tests require `uv sync --project spikes/baseline --frozen --extra gliner`, the explicit download script, then `uv run --project spikes/baseline --extra gliner pytest spikes/baseline/tests -m model -q`. Default CI skips the model test. Do not report skips as passes.

Write regression tests before functional fixes. Run targeted checks while developing and the full applicable suite at completion. Re-run container/offline checks after dependency, isolation, OCR, or deployment changes. Preserve failed evaluations; never change truth to match output.

`examples/` contains fictional PDFs, schemas and truth; `evals/generate.py` creates them. `evals/run.py` measures the corpus. `scripts/` provides setup/inventory utilities, never invoked by runtime requests. `models/` and `artifacts/` are ignored local state; do not clean up user data. Never commit private documents, credentials, weights or environments.

Before declaring completion, check pushed HEAD against `origin/main`, inspect CI, and distinguish measured results from unverified limits.

For privacy/dependency/deployment changes, build `docker build -f spikes/baseline/Dockerfile --target audit -t docjson-audit .`, then run `uv run --project spikes/baseline --extra gliner python scripts/audit_privacy.py --model-dir models/gliner2-base-v1`. Without weights, omit the model argument and disclose the missing inference coverage. The harness uses fictional inputs only; never capture sensitive documents. Raw traces remain ignored; compact evidence belongs in `docs/security/`. Do not claim this container audit verifies the whole host/browser. Native Windows execution has no equivalent enforced network boundary.


## Public benchmark handoff

Read `docs/public-benchmark.md` and `docs/benchmark-protocol.md` before evaluation changes. `bench/frozen.json` is the original audited gold set; `bench/variants-v2-frozen.json` is the scored derivative set (v1 is retained unscored history). Never edit frozen truth to match predictions. Create a new version and document source-backed corrections. Public PDF bytes/raw outputs are ignored; `bench.fetch` refuses URL drift. Some dynamic sources may no longer reproduce. Do not silently substitute downloads.

Baseline code is hash-checked; changing `spikes/baseline/src/docjson` requires a separately versioned experiment. Once viewed, these samples are regression/development data, not an untouched holdout. Keep originals, publisher groups, packets and controlled variants separate. Tests of benchmark metadata/scoring run without downloading third-party PDFs. Run commands and limitations are in the public benchmark report.

## Best-effort work

For response/threshold changes, read `docs/best-effort.md` and the best-effort plan/spec. `best_effort.py` owns template compilation/selection; `recognition.recognize_image` performs direct image OCR. Preserve strict default behavior. `payload` is always null for best effort; raw model score is never a calibrated probability. Null scores are unknown. Preserve alternatives, shared-span conflicts, missing fields and unverified row completeness.

Historical public benchmarks belong to commit `0247487`; current source intentionally fails their frozen-code guard. Use that revision in a separate checkout for original runs, or a new versioned experiment. `bench.best_effort` replays saved observed outputs, not a new holdout. The model overlay is `compose.model.yaml`; base Docker does not include model dependencies.
