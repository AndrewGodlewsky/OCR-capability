# What these spikes are for

We want to turn a business PDF and a description of the information we need (JSON Schema) into usable, traceable JSON, entirely on our own infrastructure.

The first users are people testing invoices, packing lists, and shipping documents. The business question is whether local extraction can reduce manual data entry without quietly introducing wrong facts. CPU operation is the baseline; a GPU must remain optional. No cloud document processing or hosted AI is part of the runtime.

This repository is a **working experiment**, not an enterprise product. A successful spike provides a repeatable local demonstration, sample documents, tests, measured results, and explicit limits. It must show uncertainty instead of manufacturing missing values. It must distinguish a JSON shape check from proof that the extracted facts are correct.

The owner requested a monorepo so several approaches can be implemented and compared independently. [Each spike](spikes/README.md) owns its code, dependency lock, tests and Docker build. Samples, research and decision history are shared. The baseline remains runnable; the layout/semantic successor now has a full-schema batch path. The [comparison](docs/spike2-comparison.md) uses the same 24 original PDFs and ten variants, preserving historical truth and counting failures. [Repository conventions](docs/monorepo.md).

The owner authorized implementation choices, tests, documentation, and commits/pushes to `main` on December 2, 2026. Decisions made during implementation belong in [decisions.md](decisions.md). The implementation scope is [the spike plan](docs/superpowers/plans/2026-12-02-working-spike.md); the earlier enterprise design remains a future direction, not a claim of implemented features.

## Success criteria

- A person can start the service, upload a PDF and schema, and inspect the result and its source evidence.
- CPU-only operation processes native, scanned, and mixed synthetic documents locally.
- Missing, conflicting, or unsupported values produce a review outcome, never fabricated success.
- Automated tests and an evaluation command are reproducible by the next developer or agent.
- Docker packaging works without runtime internet access after dependencies are built.
- Management can understand what was demonstrated and what investment remains.

## Outside this spike

Production SLA, high availability, ERP integration, handwriting, arbitrary JSON Schema, automatic financial posting, calibrated confidence, and guaranteed accuracy on unseen supplier documents. These require subsequent work and real customer documents.


## External benchmark extension

The owner requested diverse public PDFs and delegated research to expose where this approach fails. The extension delivers source-tracked, independently audited labels; frozen CPU measurements; controlled scan/rotation variants; a matched scalar model comparison; and a plain-language feasibility assessment. Public examples supplement, but do not replace, an authorized customer/supplier holdout. A low score is a useful result; do not tune annotations or weaken acceptance to make the spike look successful.

## Best-effort contract extension

The owner requested caller-defined JSON and per-element uncertainty so consumers can choose their own acceptance thresholds. Best-effort mode returns a schema/template-shaped data object with per-field raw model scores, alternatives and source evidence. It does not turn model scores into probabilities or approved payloads. Dynamic names/nested objects and bounded flat-object arrays are supported; arbitrary JSON Schema remains outside the spike. [Contract and examples](docs/best-effort.md).

## Management presentation

The owner requested polished architectural diagrams and HTML slides explaining the spike's pros and cons. The [presentation](docs/presentation/index.html) and [diagram gallery](docs/diagrams/index.html) explain implemented behavior, measured limitations and the separate proposed enterprise direction. Preserve benchmark denominators and distinguish observed replays from fresh holdouts when updating these artifacts.

## Confidentiality requirement

The owner requires sensitive documents to remain on the local computer. Enforce no new outbound network connections in the supported Docker runtime, audit the invoked application/library paths and test synthetic extraction under packet/native-call monitoring. Separate setup downloads and explicit local result delivery from runtime egress. Never claim that an application audit proves the entire host, browser, every native dependency or future inputs cannot leak. The [privacy report](docs/security/privacy-audit.md) is the evidence and boundary record.

## Third experiment: field confidence

The owner approved a new independent spike to test stronger visual extraction, a local correctness classifier and bounded rereading under the same benchmark standards. The goal is to recover more requested facts while making uncertainty useful to the consuming developer. Measure extraction, confidence-based filtering and actual corrections separately. A high score must not conceal absent fields, missing rows or an incomplete packet.

The [field-confidence runbook](spikes/field-confidence/README.md) describes the local NuExtract3 GPU/CPU batch path. Its fictional training/calibration/test groups demonstrate the method; only a representative supplier holdout could establish reliable production probabilities. Preserve the existing spikes and frozen public truth. Record unavailable calibration, failures and regressions as findings rather than weakening the criteria to manufacture a favorable comparison.

## Next-spike research

The owner requested deep research into alternative GitHub repositories and methods, followed by a plan. The [recommendation](docs/next-spike.md) compares layout-preserving parsers plus semantic extraction against direct-image extraction, retaining CPU operation, dynamic caller fields, evidence and containment. This research delivery does not implement the proposed stack or establish new accuracy results. The linked design and task plan define the next bounded experiment and its decision gates.


## Completed full-schema comparison

The second batch path and its complete 24-original/ten-variant comparison are implemented. It improves partial recovery but does not establish production viability: 153/486 original values correct, ten of 58 rows correct, zero exact tables/documents. The [measured comparison](docs/spike2-comparison.md), [management slides](docs/presentation/comparison.html) and [recorded failures](docs/benchmarks/layout-semantic-v2-analysis.md) are the completion evidence for this bounded goal. Post-benchmark transport repairs have separately labeled retests; frozen results are never replaced. The broader challenger/holdout/service roadmap remains open.

## Catalogue-guided component research

The owner supplied the newest local GitHub repository CSV to search for existing solutions. The [findings](docs/research/github-catalog-findings.md) preserve screening provenance, selected repositories, exact-source evidence and proposed controlled comparisons. Reuse sound document/row/source handling before expanding custom orchestration. Research-only findings do not change the local-only runtime contract or constitute a new benchmark.

The owner subsequently asked about allowing GPUs and requested pros and cons for NuExtract3 and PaddleOCR-VL-1.6. The [GPU candidate assessment](docs/research/nuextract3-gpu-candidate.md) distinguishes a stronger extraction model from an alternate document reader. It proposes a bounded comparison without changing the current CPU deployment, installing models or claiming measured gains.

## Reusable private regression evidence

The owner requested preservation of the supplied shipment and reference answers for future spikes. Keep that observed case locally with original bytes, baseline outputs and explicit schema adaptations; use the [shared scoring command](bench/local/README.md) to compare new saved predictions without publishing private data or presenting the case as a fresh holdout.

## Proposed Azure alternative

The owner requested a researched cloud proposal and management presentation. The [Azure plan](docs/azure/proposal.html) translates dynamic schemas, evidence, per-field confidence, rigorous evaluation and sensitive-data controls into a proposed Content Understanding workflow. It does not authorize document upload or replace the implemented local-only runtime. Keep cloud compatibility, cost assumptions and future acceptance gates separate from measured local results; approve the cloud data boundary before implementing or testing with sensitive documents.
