# Remaining work and decision gates

The spike is a way to make the next investment decision with evidence. Work in this order; do not replace measured quality with a larger model by default.

The [monorepo structure](monorepo.md) isolates spikes with independent locks/builds/tests and automatic discovery for registered CI commands. The [baseline](../spikes/baseline/README.md) remains runnable; [layout-semantic](../spikes/layout-semantic/README.md) now has a full-schema batch path and a [versioned comparison](spike2-comparison.md). The broader challenger, unseen-layout evaluation and service roadmap remains open.

The immediate technical work is now specified in the [next-spike recommendation](next-spike.md), [design](superpowers/specs/2026-12-02-layout-semantic-spike-design.md) and [implementation plan](superpowers/plans/2026-12-02-layout-semantic-spike.md). Compare Docling/NuExtract, reduced Paddle with the same mapper, and direct-image Qwen under explicit CPU and privacy gates. Begin with public/fictional data; the authorized customer pilot below remains a separate gate. The Docling/NuExtract full-schema batch path and complete frozen comparison now run. Qwen has only a two-image input-use control. Paddle, reliable complete tables, packet scope, confidence calibration, unseen-supplier validation and the interactive service remain pending.

| Priority | Work | Completion evidence |
|---|---|---|
| P0 | Authorized real-document corpus and evaluation | Supplier/layout holdouts; per-field and complete-row accuracy; wrong acceptance and review rates; latency and review time |
| P0 | OCR and table completeness | English model alternatives; rotations/noise; wrapped cells; merged headers; cover pages; missing repeated headers; consistent provenance; no silent omitted rows |
| P1 | Semantic extraction comparison | Compare label baseline, GLiNER2 and layout-aware alternatives on the same frozen corpus; measure accuracy at matched automatic coverage |
| P1 | Human review and correction | View source pages, edit with evidence, validate final schema, record immutable reviewer decisions and audit trail |
| P1 | Production execution/security | Durable jobs, idempotency, retry/fencing, tenant auth, quotas, retention/deletion, parser isolation, TLS, observability and restore drills |
| P1 | Release/license readiness | Container SBOM, notices, model provenance, vulnerability review and reproducible system package inputs |
| P2 | Optional GPU and integrations | Benchmark only after CPU measurements justify it; then ERP/EDI integration with explicit business rules |

## Evidence from the public benchmark

The [24-original benchmark](public-benchmark.md) is complete, plus ten correlated derivatives and a ten-case scalar model comparison. It does not complete the authorized-supplier pilot. No original candidate was fully correct; only one of 14 tables was exact. This makes spatial field/party association and complete table reconstruction the next technical experiment. Preserve the baseline, compare a local layout/table parser, and evaluate separately on new supplier/layout holdouts.

GLiNER2 top suggestions improved scalar recall from 7/61 to 25/61 while introducing 36 wrong answers. Keep semantic extraction in the comparison backlog and calibrate matched precision/coverage before any publication use. Packet segmentation and review/correction remain required. GPU work stays lower priority because measured failures are chiefly association/structure, not an established compute bottleneck.

## Pilot gate

Agree business tolerances before running the held-out set: which fields are critical, which documents must be reviewed, and what the cost of a wrong acceptance is. Do not choose an accuracy target after seeing the results. Report denominators, uncertainty, rejected documents and human effort, not just field match rates.

## Production gate

No automatic financial posting until the real-document evaluation, review workflow, operational/security work and license review are accepted by the responsible owners. A single Docker container and a successful synthetic demonstration do not establish enterprise readiness.

The [privacy audit](security/privacy-audit.md) adds enforced container egress denial, telemetry controls and repeatable monitored tests. Before sensitive organizational use, extend verification to host/browser egress, endpoint telemetry and crash submission, synchronized folders, encrypted storage/retention, and an IPv6-enabled test network. Independently review the appliance supply chain and parser isolation. These are explicit remaining confidentiality gates; application flags and the current bounded run cannot certify the whole PC. Track this work in issue 5.

The [original implementation backlog](superpowers/plans/2026-12-02-document-extraction.md) remains a deeper technical reference. The current spike deliberately does not implement its durable queue, tenants, review editing or SLA commitments.

## GitHub tracking

- [Spike 2: compare local layout and semantic extraction with image-to-JSON](https://github.com/AndrewGodlewsky/OCR-capability/issues/7)
- [Pilot: evaluate authorized real documents with supplier-layout holdouts](https://github.com/AndrewGodlewsky/OCR-capability/issues/1)
- [Improve OCR and table completeness without silent omissions](https://github.com/AndrewGodlewsky/OCR-capability/issues/2)
- [Benchmark GLiNER2 semantic extraction against the label baseline](https://github.com/AndrewGodlewsky/OCR-capability/issues/3)
- [Build a source-linked human review and correction workflow](https://github.com/AndrewGodlewsky/OCR-capability/issues/4)
- [Production readiness: durable jobs, isolation, operations and distribution review](https://github.com/AndrewGodlewsky/OCR-capability/issues/5)

## Best-effort and calibration follow-on

Caller-shaped schema/template responses, raw field scores, conflicts/alternatives and direct image input are now implemented. Calibrated probabilities are not. Next collect labeled predictions on a separate calibration split, define critical-field costs, measure precision/coverage by field family and provider, and test once on supplier/layout holdouts. Preserve score version/provenance and monitor drift. Array completeness still requires the layout/table work; a high scalar score cannot approve a transaction.

Tracking: [Per-field calibration and caller thresholds](https://github.com/AndrewGodlewsky/OCR-capability/issues/6).

## Priorities after the full-schema comparison

The [completed comparison](spike2-comparison.md) doubles correct values and rows on originals, yet returns no exact table or document. Preserve the baseline: ten documents improve and six regress. Next measure coherent source grouping/valid evidence references, relevant-table and row selection, and packet scope as separate changes. Add a fallback for pages with missing parser text. Test any row/correctness classifier on separate labels; it is not a substitute for obtaining the missing text.

The parser JSON-channel defect is a transport correction, with an isolated retest rather than a rewritten benchmark. An engineering fix to that failure does not establish extraction quality or resolve the dropped table cells in the warning. Uniform model-backed CI command registration remains separate from the working batch path and measured result.

The [catalogue-guided review](research/github-catalog-findings.md) narrows the next implementation choices: coherent reading units and packet invariants from ContextGem/ExtractThinker; one gmft/TATR table comparison or pinned Dolphin-1.5 region reader; strict source and advisory reconciliation checks. Keep each intervention separately measured, and keep version-specific model-license and offline-runtime admission ahead of integration. These candidates remain proposed.

## Priorities after the NuExtract3 experiment

The [third spike](spike3-comparison.md) establishes a stronger visual extraction baseline while exposing evidence coverage and confidence-data limitations. Preserve the three independent projects and the exact fictional/public fixtures.

1. Improve association between correct values, physical table cells and printed sources. Measure recovered coverage and newly introduced errors separately. Preserve duplicate rows, page order and unknown completeness.
2. Collect authorized supplier examples that include actual wrong predictions, ambiguous fields, scans and packet failures. Preassign supplier/layout groups; keep training, calibration and final holdout separate. The current fictional data produced no wrong training/calibration proposals and cannot fit an error detector.
3. Fit and compare a small correctness classifier only when both outcomes are represented. Evaluate against a simple constant/predefined-rule baseline, report precision and useful coverage, and keep unsupported-domain probabilities unavailable.
4. Retest any crop/physical-row rereading as a new arm. Index-only table rereading regressed correct values in the initial smoke; scalar rereading has its own saved comparison. Agreement is not independent proof.
5. Before enterprise use, complete the human correction workflow, retention/access controls, runtime and host security review, representative load tests, and version-specific distribution review. The batch spike is not a production service contract.
