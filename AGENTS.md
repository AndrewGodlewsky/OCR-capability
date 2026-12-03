# Document extraction monorepo handoff

Read [intent](intent.md), [decisions](decisions.md), [architecture](architecture.md), then [monorepo conventions](docs/monorepo.md). This repository contains experiments, not a production enterprise contract.

## Choose the project

- `spikes/baseline/`: implemented local PDF/image extraction and protected demo. Read its [AGENTS.md](spikes/baseline/AGENTS.md) before touching it **or its root adapters**.
- `spikes/layout-semantic/`: full-schema batch mapper and versioned comparison. Read its local handoff and comparison report before extending it. Broader challenger/holdout/service gates remain pending; uniform command registration stays planned.
- `spikes/field-confidence/`: NuExtract3 GPU/CPU batch extraction and confidence experiment. Before changing extraction, evidence, fitting or benchmarks, read its [handoff](spikes/field-confidence/AGENTS.md) and [runbook](spikes/field-confidence/README.md). Keep synthetic calibration separate from public transfer and production probability claims.
- `python scripts/spikes.py list` shows status; `check` validates manifests; `run <id> <command>` invokes declared operations from repository root. CI discovers implemented spikes automatically.
- Each spike owns an independent Python project, lock, source, tests and Dockerfile. No shared uv dependency workspace. Scope lint/format to the owning spike and explicitly shared tooling; never impose one spike's rules on siblings.

## Repository boundaries

Shared `examples/` and frozen `bench/` labels/reports stay at repository root. `bench/` execution code, `evals/`, model provisioning, UI tests and privacy scripts are currently **baseline adapters**, not a generic provider interface. Preserve benchmark truth and historical reports; new algorithms need new experiment IDs, pinned provenance and separate reports. The observed corpus is development data, not a new holdout.

Root `compose.yaml`/`compose.model.yaml` still launch baseline. `models/`, `artifacts/` and `.env` remain ignored local state; never print tokens or move/delete user data. The old root `.venv` is inactive after source relocation. Select `--project spikes/baseline` explicitly; retain `--extra gliner` during model work. New spikes must use separate image tags, output namespaces and ports/Compose project names.

## Non-negotiable behavior

- No hosted document/inference APIs, runtime downloads, external schema references or secret-bearing worker environments. Setup downloads are explicit. CPU baseline; GPU optional.
- Sensitive workloads use enforced Docker egress denial before Python imports, then UID 10001/all capabilities dropped. Read [privacy audit](docs/security/privacy-audit.md). Native Windows and whole-host/browser controls are separate boundaries.
- Every accepted scalar needs source evidence. Missing/conflicting facts and unknown completeness block publication. Best-effort approval payload stays null; raw scores are not probabilities. Repeated physical rows remain distinct and ordered.
- No browser/UI automation unless explicitly requested. HTTP/Node checks are available; unperformed visual checks stay unverified.
- Record material tradeoffs in decisions.md, keep the management brief readable, and update affected architecture/intent/roadmap docs. No generic agent frameworks or persistence without demonstrated need.

## Verification and publishing

Write regression tests before functional fixes. Run affected spike tests, meaningful integration/evaluation checks and lint/format. Build/run offline containers after path/dependency/deployment/OCR changes. Baseline privacy changes require the real-model audit when local weights exist; the exact commands and invariants are in its handoff. Never report model skips as inference passes or change truth to match output.

Repository checks: `python -m unittest discover -s scripts -p 'test_*.py'`, `python scripts/spikes.py check`, and `node --test scripts/test_ui.mjs scripts/test_presentation.mjs`. Shared Python checks include comparison reporting and undefined-precision behavior.

The owner requests commits/pushes to `main`; no force pushes or history rewrites. Check clean/known changes, pushed HEAD against origin/main and final CI. State measured results separately from planned capabilities and unverified limits.
