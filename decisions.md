# Decisions

Each entry records the choice, why, and its consequence. New evidence can replace a decision; retain its history.

## D001 — Deliver a bounded working spike before the enterprise backlog (2026-12-02)

Use Python 3.12, FastAPI, a CLI, and one Docker image. Start with synchronous, isolated extraction requests and no persistent document store. This makes the complete path easy to run and test. Durable queues, tenants, review editing, and HA remain future work. The earlier enterprise plan is intentionally broader than this implementation.

## D002 — Establish an explainable CPU baseline, then measure GLiNER2

Use PDF text and geometry first; RapidOCR/ONNX handles raster content locally. Match explicit field labels and table headers using property names, titles, and optional `x-labels`. Evaluate an optional, locally downloaded GLiNER2 adapter for semantic candidates. Model-only matches are uncalibrated and require review. A label baseline gives us something measurable against which to judge the model; it is not a claim of general document understanding.

## D003 — Defer Docling and narrow the schema subset

The initial spike uses pdfplumber table geometry and OCR word positions, avoiding a second large layout model before the baseline is measured. Support closed nested objects, scalar leaves, and bounded arrays of flat objects. Reject references, schema combinators, regex, and nested arrays explicitly. Record these gaps rather than silently accepting unsupported schema semantics. Revisit Docling when held-out complex table layouts demonstrate the need.

## D004 — Keep uncertain results separate from accepted payloads

An accepted response contains `payload` and evidence. A review response contains `candidate`, issues, and evidence, with `payload: null`. All requested leaves must be resolved for automatic acceptance, including optional and nullable leaves; nullable does not authorize guessing absence. No defaults, constants, calculations, or unit conversion create facts. JSON Schema validation is necessary but does not certify factual accuracy.

## D005 — Work on main and preserve the other checkout

The repository's clean original checkout at `A:/Claude/OCR-capability` occupied `main`. Detached that clean checkout at its existing commit, then switched the active Orca workspace to `main`, preserving its planning files. All implementation commits and pushes will target `main`, as requested. No force push or history rewrite is needed.

## D006 — Synthetic data is development evidence only

Generate fictional PDFs and expected JSON together, including native, scanned, and mixed variants. Do not imply these results predict production accuracy. Supplier-layout holdouts and real authorized documents are the next evaluation gate.
