# Build and compare independent spikes

Each spike tests an extraction approach independently. Sharing a repository gives us one set of business objectives, source-tracked samples and decision history; separate dependency locks prevent a new OCR/model stack from breaking the working baseline.

```text
spikes/
  baseline/           implemented: Python project/lock, src, tests, deploy, Dockerfile
  layout-semantic/    full-schema batch path; broader experiment/registration pending
examples/            shared fictional PDFs, schemas and truth
bench/               frozen public labels and historical baseline evaluation adapters
evals/               baseline synthetic generator/scorer
scripts/             repository runner and explicitly baseline-specific setup/audit tools
docs/                research, measured reports, security evidence and management material
models/              ignored existing baseline weights; future weights use spike subdirectories
artifacts/           ignored local data/results; future runs use artifacts/<spike>/<run-id>/
```

`spikes/<id>/spike.json` is the command/status register. `planned` means the full experiment is not registered for the uniform command matrix. An explicitly documented implementation increment may have its own foundation checks while broader gates remain pending. `implemented` requires a README, independent `pyproject.toml`/`uv.lock`, Dockerfile, and explicit build/test/audit commands. The root runner validates manifests, invokes argument arrays without a shell, runs from repository root even when invoked elsewhere, and propagates command failures. It is developer tooling for trusted repository manifests, not a sandbox for untrusted commands.

## Daily commands

From repository root:

```sh
python scripts/spikes.py list
python scripts/spikes.py check
python scripts/spikes.py run baseline sync
python scripts/spikes.py run baseline test
python scripts/spikes.py run baseline build
python scripts/spikes.py run baseline test-offline
python scripts/spikes.py run baseline evaluate
docker compose up --build -d
```

The last command retains the working baseline demo on localhost:8000. `build` produces its test image; Compose builds the protected runtime. The [baseline manifest](../spikes/baseline/spike.json) also provides lint, format checks, UI tests and privacy-audit commands. `sync`/`test` use the baseline environment without optional GLiNER packages. During model work use the explicit `--extra gliner` commands in the [baseline guide](../spikes/baseline/README.md); a uv run without that extra may remove it.

All application Python commands now require `--project spikes/baseline`, and pytest needs `spikes/baseline/tests`. Direct builds use `docker build -f spikes/baseline/Dockerfile ... .`. The original root `.venv` is left untouched as user-local state; it contains an obsolete editable source path and is not the active project. Use the new environment rather than invoking its old entry points. Existing weights, downloaded documents, reports and `.env` have not moved.

## Add another spike

1. Create `spikes/<lowercase-id>/README.md`, describing the hypothesis, scope, input/output contract, evidence policy and success/failure criteria. Add local `AGENTS.md` for its invariants.
2. Start with a planned manifest, for example:

   ```json
   {
     "id": "my-experiment",
     "status": "planned",
     "description": "The hypothesis this experiment will test",
     "commands": {}
   }
   ```

3. Implement its own source, tests, Python project and frozen dependency lock. Use an independent environment; incompatible subcomponents can have additional isolated locks. Importing a sibling's private package or resolving its dependencies implicitly couples the experiments. If code genuinely becomes shared, extract and version that interface explicitly.
4. Add a Dockerfile using repository-root context and selected COPY paths. Provision all assets during explicit setup. Runtime must remain offline and must not inherit hosted defaults or credentials. Each implemented spike needs meaningful `sync`, `lint`, `format`, `test`, `build`, `test-offline`, `evaluate`, `build-audit` and `privacy` commands. Values are argument arrays; use the baseline manifest as an example, replacing paths and image tags. Optional extra commands are allowed.
5. Give images, Compose projects/ports and output directories distinct names. Keep private files, weights, temporary results and environments ignored. Reuse shared sample bytes without changing frozen truth. New experiments need their own source/model/config hashes and reports; never relabel seen data as a holdout.
6. Change status to implemented only after its actual build, tests, offline evaluation and privacy audit work. Run `python scripts/spikes.py check` and `matrix`. CI automatically adds an independent job for every implemented spike; planned entries remain visible in the catalogue and direct execution fails clearly.

The manifest validates the presence and shape of commands, not their scientific adequacy or security. Reviewers must verify that tests exercise real behavior and the audit covers that spike. Shared evaluation data does not mean shared correctness claims: the existing `bench/` runner imports the baseline and is not a plug-in interface for arbitrary models. A new scorer must state its normalization/denominators and preserve failures before comparing results.

## Evidence and migration boundaries

Historical reports, model trust anchors, PDF fixtures and frozen annotations remain intact. Source hash keys retain their original `src/docjson/...` logical names after relocation; missing source trees now fail closed. The old public benchmark still requires its historical revision because extraction behavior had already changed before this monorepo migration. Use [the benchmark protocol](benchmark-protocol.md).

Moving folders does not prove new extraction accuracy. The monorepo verification reruns the baseline, including actual model inference and containment checks, and records a new audit rather than overwriting historical evidence. No browser automation is part of the check.

## Private regression cases

The [private shipment evaluations](../bench/local/README.md) are available locally as `artifacts/local-evals/shipment-v1` and `artifacts/local-evals/shipment-02-v1`. Select the second with `--case shipment-02-v1`; the first remains the default. Its committed descriptor pins the private manifest, while `scripts/local_eval.py` verifies bytes and grades saved combined predictions from any spike. Keep documents, reference answers and result values local; never expose the whole fixture to an inference worker. These are observed regression cases, not fresh holdouts. CI tests the scorer with invented fixtures only.
