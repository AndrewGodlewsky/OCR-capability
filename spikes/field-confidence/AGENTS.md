# Field-confidence experiment handoff

Read the [spec](../../docs/superpowers/specs/2026-12-03-field-confidence-spike.md) and [execution ledger](../../docs/superpowers/plans/2026-12-03-field-confidence-spike.md). Independent project/lock/images; never import sibling private packages. Preserve frozen benchmark truth and historical reports.

No hosted services, runtime downloads, remote Docker endpoints or document-bearing network access. Worker runs in `--network none` before imports, UID 10001, no capabilities, read-only inputs/root. GPU exposure is explicit and needs its own audit. No host credentials or Docker socket inside workers.

Keep raw responses, typed proposals, grounded candidates and confidence-selected candidates distinct. `payload` is null. Probability outside the validated calibration domain is null; exploratory estimates must be labeled. Every accepted scalar needs source evidence; completeness is separate. Preserve equal physical rows and source order. Do not repair truncated JSON into apparently complete success.

Split groups before inference; correlated originals/variants remain together. Never include truth, filenames or test statistics as classifier features. Threshold selection uses calibration data only. Public examples are seen development data. All model failures/timeouts count in extraction denominators.

Write regression tests before fixes, run own tests/lint and real offline inference after runtime changes. Record model/source/image hashes and unsuccessful attempts. Main publishing is authorized; no force pushes. This spike is under construction, not benchmarked or registered as implemented yet.
