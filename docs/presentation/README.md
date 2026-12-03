# Presenting the document-to-JSON experiments

Start with the [eight-slide comparison](comparison.html) and its [speaker notes](comparison-notes.md). It presents the completed 24-original / ten-variant experiment, the new process, costs, failure modes and remaining gates. Open the HTML locally in Brave; GitHub shows its source. Allow about eight minutes. The message is: **the second approach recovers more correct information, but neither approach delivers reliable complete documents.**

The [16-slide baseline briefing](index.html) and [six-view baseline architecture gallery](../diagrams/index.html) remain historical context. The [new batch architecture](../diagrams/07-layout-semantic.html) explains the second implementation. Neither deck claims production readiness or calibrated confidence. The comparison deliberately retains two integration failures; separate transport retests do not replace its scores.

## Present and edit

- Arrow keys, Space, Page Up/Down, swipe or the arrow buttons move between slides. Home/End jump to the beginning/end. A URL fragment such as `#3` selects a slide.
- Press **N** for speaker notes. A separate [speaker-notes document](speaker-notes.md) is available for rehearsal and printing.
- Press **E**, then click a text line to edit a local copy. Keep lines short; editing does not automatically reflow artwork. Press Escape to leave editing or close notes.
- **Save HTML** or Ctrl/Cmd+S downloads the current presentation. This does not overwrite repository sources. A downloaded standalone file retains its artwork, notes and font licenses; relative companion-document links require the original folder structure.
- Use **Full screen**, or the browser's own full-screen command. Hover or focus the bottom controls to reveal them fully. Print styling provides one slide per landscape page; browser print output has not been manually checked.

## Suggested baseline demonstration

1. Start the baseline with `docker compose up --build -d`. Open `http://127.0.0.1:8000` manually.
2. Load a fictional native invoice example; inspect the JSON and its source evidence.
3. Show best-effort mode with a caller-defined template. Explain that template values describe types, not answers. Missing fields remain visible.
4. Show a scan that requires review. Then return to slide 9 and explain the public benchmark.

For model scores, use the already documented [model setup and Compose overlay](../../README.md). Without the optional model, baseline values have unknown numerical confidence. Do not describe a score of 0.99 as 99% correctness. Do not use the easy fictional demo to imply real-world accuracy.

## Architecture coverage

| View | Question it answers |
|---|---|
| [01 — Overview](../diagrams/01-overview.html) | What enters and leaves the local service? |
| [02 — Reading and extraction](../diagrams/02-reading-and-extraction.html) | How do native text, OCR, label/table matching and GLiNER2 relate? |
| [03 — Response policy](../diagrams/03-response-policy.html) | Why are strict payloads and best-effort candidates different? |
| [04 — Runtime](../diagrams/04-runtime.html) | What runs in Docker, and where are the operational limits? |
| [05 — Confidence and evidence](../diagrams/05-confidence-and-evidence.html) | How can caller-shaped JSON carry traceable uncertainty? |
| [06 — Enterprise direction](../diagrams/06-enterprise-direction.html) | Which capabilities would a future product need? |

These are complementary architecture views, not six separate services. Dashed future components are proposals. The runtime boundary is a container boundary, not an assertion of complete network isolation or tenant security.

## Evidence behind the historical baseline slides

| Slides | Authoritative source / qualification |
|---|---|
| 1–7 | [Current architecture](../../architecture.md), [best-effort contract](../best-effort.md), [subsequent privacy hardening](../security/privacy-audit.md). The invoice and 0.97 score in view 05 are illustrative. |
| 8–10 | [Public benchmark](../public-benchmark.md), [machine-readable baseline](../benchmarks/public-baseline.json). Extraction baseline `a9b5ee1`, results published at `0247487`: 24 originals, 77/486 values, 5/58 rows, 0/24 exact documents, 0 accepted. The current wrapper was not rerun as a new public benchmark. |
| 11 | [Matched model comparison](../benchmarks/model-comparison.json): 61 scalar fields across ten cases; 7 baseline versus 25 model top choices correct. Arrays excluded. |
| 12 | [Best-effort replay report](../benchmarks/best-effort-v1.json) and [interpretation](../best-effort.md). Saved outputs from already observed cases; neither fresh inference nor calibration. |
| 13–15 | [Management brief](../management-brief.md), [roadmap](../roadmap.md), [license assessment](../research/gliner2-assessment.md). No ROI, budget, staffing or delivery-date claim. |
| 16 | [Run instructions](../../README.md), [verification record](../verification.md). Use fictional examples; public download access is not redistribution permission. |

## Maintain the artifacts

`build.py` supplies the historical baseline material; `build_comparison.py` supplies the new eight-slide comparison and diagram 07 from the completed report. `deck.css`, `deck.js` and `viewport-base.css` supply the presentation shell. Generated files are committed for immediate use; edit sources and regenerate rather than changing their embedded copies independently.

```sh
python -X utf8 docs/presentation/build.py
python -X utf8 docs/presentation/build_comparison.py
python scripts/layout_comparison_report.py docs/benchmarks/layout-semantic-v2.json docs/benchmarks/layout-semantic-v2-tables.md
node --test scripts/test_presentation.mjs
uv run --project spikes/layout-semantic ruff check docs/presentation/build.py
uv run --project spikes/layout-semantic ruff format --check docs/presentation/build.py docs/presentation/build_comparison.py
```

Building uses only the Python standard library, requires no network and also writes ignored SVG preview artifacts under `artifacts/presentation-preview/`. No document-processing behavior or dependency was changed for this presentation.

Visual direction: the existing application's navy and teal, warm paper, one restrained rust focal color, Instrument Serif headings and Geist labels. Typography is embedded for offline use. This is a project-local visual choice under the owner's delegated design authority; global skill profiles were left unchanged. The diagram-design and frontend-slides skills informed the layout; the owner's no-browser-automation instruction took precedence over their browser preview steps.

Validation: SVG artwork was rendered offline with resvg and visually inspected; actual bundled-font text extents, including bold weights, and diagram geometry were checked. Navigation was exercised through the actual embedded script using Node, including narrow-screen uniform scaling. The diagram skill's safety checker rejects embedded font data URLs. Copies with only font-face rules removed were checked for the remaining accessibility and SVG constraints; its conservative character-width estimates also flag some labels that fit when measured with the actual fonts. Local checks separately verified font bytes, links, IDs, encoding and actual text fit; the geometry checker reported no findings. These documented exceptions do not constitute a full pass of the upstream safety checker on the deliverables. No browser UI automation or manual browser/print check was performed.

Fonts are redistributed unmodified under their bundled SIL Open Font Licenses. [Font provenance](fonts/README.md) records sources and hashes; complete notices are also embedded in each standalone HTML artifact.

The current comparison is sourced from [the complete report](../benchmarks/layout-semantic-v2.json), [generated tables](../benchmarks/layout-semantic-v2-tables.md), [diagnostics](../benchmarks/layout-semantic-v2-analysis.md) and [privacy scope](../security/spike2-full-privacy.md). All eight new SVG slides were rendered and visually inspected offline; bundled-font text measurements found no overflow. Node tests cover the actual eight-slide controller, notes and boundaries. Browser appearance and printing remain unverified.

## Third-spike presentation

Open [the eight-slide field-confidence briefing](confidence.html), [speaker notes](confidence-notes.md), and [architecture diagram 08](../diagrams/08-field-confidence.html). The deck separates the strong NuExtract3 proposal result, source-check coverage loss, unavailable calibration and harmful rereading. Its inputs are the completed A/C reports and final privacy receipts; it refuses partial measurements.

Regenerate with `python scripts/field_confidence_report.py` and `python -X utf8 docs/presentation/build_confidence.py`. These use the existing offline shell and embedded licensed fonts. CI reproduces the artifacts and tests their actual navigation script without a browser.

All eight third-spike slides and diagram 08 were rendered and inspected offline. Actual embedded-font measurements found no overflow; geometry had no findings. The font-face-sanitized diagram retains 12 conservative text-width warnings in the upstream safety checker, despite fitting with the actual fonts; that is a documented exception, not a claim of an unmodified checker pass. Local links, font bytes, encoding, unique IDs and all 14 Node checks passed. Browser appearance and print layout remain unverified.
