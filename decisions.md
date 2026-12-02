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

## D007 — Require review for all OCR results after measured false acceptance

The first nine-document evaluation accepted two scanned shipping documents whose candidates differed from truth. Their OCR scores were not low enough to trigger the original threshold. Preserve that failed experiment in `docs/evaluation-initial-unsafe.json`. All OCR and mixed-page results now require review, even when the candidate validates against the schema. This intentionally reduces automatic coverage until real-document calibration supports a safer policy. The scan candidates remain available with evidence for testing; the service does not silently repair OCR using fixture knowledge.

## D008 — Use semantic model labels, but keep model output experimental

GLiNER2 2.2.0 with the pinned base-v1 checkpoint loaded and ran on CPU offline. A generic entity label (`value`) produced high-scoring wrong currency/amount spans from table rows. Preserve the initial suggestions in `docs/models/gliner-initial-suggestions.json`; supply the schema field path as a meaningful entity label in the adapter. Source-grounded text and high model scores still do not prove the field's meaning. Model suggestions remain a separate CLI experiment requiring review; they never override the baseline payload.

## D009 — Minimize format dependencies and use CPU-only PyTorch

Only date/date-time formats are supported, so depend on `jsonschema` plus `rfc3339-validator`, instead of the broad format extra that introduced an unnecessary GPL-licensed URI parser. Pin PyTorch resolution to its CPU wheel index. GPU acceleration remains a future, separately tested deployment rather than an untested CUDA dependency in the CPU image.

## D010 — Require explicit table coverage on every page

A regression test demonstrated that a native continuation page without repeated headers could otherwise be omitted while publishing the first page's rows. Require a complete matching table header on every page when an array is requested. Cover pages and unsupported continuations consequently need review. This conservative gate is preferable to asserting complete line items without layout/continuation analysis; revisit with Docling and held-out table tests.

## D011 — Separate offline proof from the interactive networking profile

Docker 29 in this environment left the host port unpublished on the internal-only bridge; HTTP connection tests failed while container health passed. Use a normal bridge with a loopback-only published port for the interactive single-container demo. Prove offline behavior separately with `docker run --network none`. Runtime code has no hosted inference calls, but the interactive Compose profile does not enforce an egress firewall. Production deployment must add network policy; do not claim application offline flags prevent every possible socket connection.

## D012 — Close native false-acceptance paths found in independent review

The reviewer reproduced wrong accepted results beyond the development templates. Added regression tests before fixes: preserve colon-containing item descriptions; send uncertain summary/footer boundaries to review; reject unrequested/unmapped physical table headers; reject the same evidence span assigned to different fields or arrays; flag side-by-side scalar labels; require decimal-to-JSON-number round trips without value loss. These checks deliberately prefer review to incomplete or misassigned native data. Proper physical-column/role modeling remains future work.

The review also found an old accepted download could remain available after loading new inputs. Classified that as a data-association risk, cleared results on input changes, and discard in-flight responses when inputs changed. Two dependency-free Node tests exercise actual page handlers without controlling a browser. Tiny-number underflow was likewise treated as a correctness issue despite its unusual input.
