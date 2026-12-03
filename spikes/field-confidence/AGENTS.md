# Field-confidence experiment handoff

Read the [spec](../../docs/superpowers/specs/2026-12-03-field-confidence-spike.md) and [execution ledger](../../docs/superpowers/plans/2026-12-03-field-confidence-spike.md). Independent project/lock/images; never import sibling private packages. Preserve frozen benchmark truth and historical reports.

No hosted services, runtime downloads, remote Docker endpoints or document-bearing network access. Worker runs in `--network none` before imports, UID 10001, no capabilities, read-only inputs/root. GPU exposure is explicit and needs its own audit. No host credentials or Docker socket inside workers.

Keep raw responses, typed proposals, grounded candidates and confidence-selected candidates distinct. `payload` is null. Probability outside the validated calibration domain is null; exploratory estimates must be labeled. Every accepted scalar needs source evidence; completeness is separate. Preserve equal physical rows and source order. Do not repair truncated JSON into apparently complete success.

Split groups before inference; correlated originals/variants remain together. Never include truth, filenames or test statistics as classifier features. Threshold selection uses calibration data only. Public examples are seen development data. All model failures/timeouts count in extraction denominators.

Write regression tests before fixes, run own tests/lint and real offline inference after runtime changes. Record model/source/image hashes and unsuccessful attempts. Main publishing is authorized; no force pushes. [Runbook](README.md) owns setup and explicit commands. Registry `planned` means the uniform nine-command interface is pending; CI's model-free checks are separate from local model evidence.

Confidence artifacts bind the immutable image, Python/lock/assets and engine/OCR/Debian inventory. A runtime rebuild can invalidate an artifact even when Python source is unchanged. Refit and reevaluate; preserve old observations. Only the host CLI resolves and supplies the actual immutable image ID. Direct worker invocation is outside the supported sensitive-document interface.

Freeze package source and image before starting all-case benchmarks. Do not edit package files during a run: the host process has already imported code, while a later inventory could read different bytes. Stop/restart under a new output namespace after a material fix. Root report/presentation sources may change independently. The pre-review v1 run remains historical engineering evidence; final runs use v2 namespaces.

Scalar rereading is limited to four fields with observable source locations. Array indices do not establish physical-row identity, so array rereading is excluded. Preserve `base`, revised proposals and disagreement withholding. Report correction gains and regressions separately from confidence filtering. B's filtered views must retain failed/empty cases and original/variant denominators with the unchanged scorer.
