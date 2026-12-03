# Azure document intelligence proposal

Open the [repository-root proposal](../../proposal.html) or the [complete HTML proposal](proposal.html) for the reading version and interactive cost calculator. Open the [20-slide presentation](presentation.html) for a management meeting. Both embed their fonts, scripts and artwork; neither makes automatic network requests. Source links navigate only when selected. This is a researched proposal, not a deployed service or a measured Azure benchmark.

The deck uses arrow keys, Page Up/Down, Home/End and swipe navigation. `N` opens speaker notes, `E` enables editing, and Save HTML exports the current deck. [Speaker notes](speaker-notes.md) also work as a separate handout. The reading proposal uses normal scrolling and includes print styling.

## What is included

- Three standalone architecture views: [workflow](workflow.html), [confidence policy](confidence.html), and [network/data boundary](security.html).
- A schema and response contract, async setup sequence, failure handling, security/retention limits, evaluation gates and phased delivery proposal.
- Verified unit rates separated from token, retry, platform, reviewer and implementation assumptions. The local calculator changes no cloud resources and stores no input values.
- Primary-source research: [capability/evaluation](../research/azure-proposal-capability-evaluation.md), [security/setup](../research/azure-proposal-security-setup.md), and [cost model](../research/azure-proposal-cost-model.md).

The owner expects approximately 10,000 pages per month; the calculator already defaults to that volume. The 100,000- and 1-million-page comparisons are growth scenarios. The planning baseline uses East US retail meters and a proposed GPT-5.2 US Data Zone deployment, subject to actual analyzer support, subscription availability and geography approval. The 20% review-rate calculator default is a future scenario; the initial pilot reviews every result. Initial cloud use of the private shipment fixtures requires data-owner authorization. No private documents or values are embedded here.

## Maintain and verify

Edit `proposal-body.html`, `proposal.css`, `cost-model.js`, `proposal.js` and [the builder](../presentation/build_azure.py), then regenerate. Do not edit generated HTML or speaker notes independently. The builder also writes `proposal.html` at repository root with adjusted relative links; CI checks that copy for drift. The builder reuses the existing licensed fonts and tested presentation controller without changing the historical decks.

```sh
python -X utf8 docs/presentation/build_azure.py
node --test scripts/test_ui.mjs scripts/test_presentation.mjs scripts/test_azure_proposal.mjs
python -m unittest discover -s scripts -p 'test_*.py'
python scripts/spikes.py check
uv run --offline --no-sync --project spikes/field-confidence ruff check --config spikes/baseline/pyproject.toml docs/presentation/build_azure.py
uv run --offline --no-sync --project spikes/field-confidence ruff format --check --config spikes/baseline/pyproject.toml docs/presentation/build_azure.py
```

CI regenerates these artifacts and fails on a committed-output difference. Node tests exercise cost arithmetic, invalid/empty inputs, zero volume, document-based review costs, reset behavior, the actual embedded script, slide boundaries, notes and narrow-screen uniform scaling. Calculator tests were run red before implementation and pass afterward.

Visual direction follows the established project palette: warm paper, navy/teal, a restrained rust accent, Instrument Serif headings and Geist text. The frontend-slides and diagram-design skills informed the work. Existing delegated design authority and project styling were reused; global skill configuration was not modified. Three diagrams use a wide logical/network architecture layout and are split to keep each under nine nodes. The network view distinguishes customer VNet endpoints from managed Azure services.

All 20 slide artworks and three diagrams were rendered with the existing offline resvg tool and inspected. Font measurements caught two oversized labels and one tight label; these were shortened and rechecked. Final actual-font bounds and diagram geometry checks pass. The diagram skill's original self-check flags the two embedded font data URLs; font-face-sanitized copies pass, and local verification checks the embedded bytes against the repository fonts. This is a documented checker exception, not an unmodified self-check pass.

Browser/UI automation was not used, in accordance with the owner's preference. Full browser layout of the scrolling proposal, browser rendering of the deck and printing remain unverified. Before presenting, manually open both files in Brave, test the calculator and slide controls, and review print preview if a printed/PDF copy is needed. Offline SVG review does not substitute for those checks.
