# Remaining work and decision gates

The spike is a way to make the next investment decision with evidence. Work in this order; do not replace measured quality with a larger model by default.

| Priority | Work | Completion evidence |
|---|---|---|
| P0 | Authorized real-document corpus and evaluation | Supplier/layout holdouts; per-field and complete-row accuracy; wrong acceptance and review rates; latency and review time |
| P0 | OCR and table completeness | English model alternatives; rotations/noise; wrapped cells; merged headers; cover pages; missing repeated headers; consistent provenance; no silent omitted rows |
| P1 | Semantic extraction comparison | Compare label baseline, GLiNER2 and layout-aware alternatives on the same frozen corpus; measure accuracy at matched automatic coverage |
| P1 | Human review and correction | View source pages, edit with evidence, validate final schema, record immutable reviewer decisions and audit trail |
| P1 | Production execution/security | Durable jobs, idempotency, retry/fencing, tenant auth, quotas, retention/deletion, parser isolation, TLS, observability and restore drills |
| P1 | Release/license readiness | Container SBOM, notices, model provenance, vulnerability review and reproducible system package inputs |
| P2 | Optional GPU and integrations | Benchmark only after CPU measurements justify it; then ERP/EDI integration with explicit business rules |

## Pilot gate

Agree business tolerances before running the held-out set: which fields are critical, which documents must be reviewed, and what the cost of a wrong acceptance is. Do not choose an accuracy target after seeing the results. Report denominators, uncertainty, rejected documents and human effort, not just field match rates.

## Production gate

No automatic financial posting until the real-document evaluation, review workflow, operational/security work and license review are accepted by the responsible owners. A single Docker container and a successful synthetic demonstration do not establish enterprise readiness.

The [original implementation backlog](superpowers/plans/2026-12-02-document-extraction.md) remains a deeper technical reference. The current spike deliberately does not implement its durable queue, tenants, review editing or SLA commitments.

## GitHub tracking

- [Pilot: evaluate authorized real documents with supplier-layout holdouts](https://github.com/AndrewGodlewsky/OCR-capability/issues/1)
- [Improve OCR and table completeness without silent omissions](https://github.com/AndrewGodlewsky/OCR-capability/issues/2)
- [Benchmark GLiNER2 semantic extraction against the label baseline](https://github.com/AndrewGodlewsky/OCR-capability/issues/3)
- [Build a source-linked human review and correction workflow](https://github.com/AndrewGodlewsky/OCR-capability/issues/4)
- [Production readiness: durable jobs, isolation, operations and distribution review](https://github.com/AndrewGodlewsky/OCR-capability/issues/5)
