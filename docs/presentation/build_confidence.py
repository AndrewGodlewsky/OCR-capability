"""Build the third-spike architecture and briefing from completed measurements."""

import json
from html import escape
from pathlib import Path

from build import (
    ACCENT,
    INK,
    MUTED,
    PAPER,
    TEAL,
    arrow,
    html_page,
    lines,
    rect,
    slide,
    svg,
    text,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def architecture():
    slug = "field-confidence"
    body = text(
        40,
        68,
        "Read the document. Check the evidence. Measure uncertainty.",
        43,
        family="Instrument Serif",
    )
    body += text(
        40,
        122,
        "A local batch experiment; every response still requires review.",
        25,
        fill=MUTED,
    )
    body += rect(290, 190, 930, 535, PAPER, TEAL, "8 6")
    body += text(
        310,
        222,
        "ISOLATED WORKER · NO OUTBOUND NETWORK · OPTIONAL GPU",
        18,
        fill=TEAL,
        weight=600,
    )
    for path in (
        "M 250 340 H 330",
        "M 570 340 H 630",
        "M 870 340 H 930",
        "M 450 430 V 478 Q 450 486 458 486 H 892 Q 900 486 900 478 V 398 Q 900 390 908 390 H 930",
        "M 1050 430 V 550",
        "M 870 625 H 930",
        "M 1170 625 H 1280",
    ):
        body += arrow(slug, path)
    body += arrow(
        slug, "M 1110 270 V 248 Q 1110 240 1102 240 H 758 Q 750 240 750 248 V 270", True
    )
    body += rect(850, 228, 220, 24, PAPER, PAPER, radius=0)
    body += text(864, 246, "Scalar reread · max 4", 16, fill=MUTED)

    def box(x, y, w, title, description, focal=False):
        return (
            rect(
                x, y, w, 160, "#f5e9e1" if focal else "white", ACCENT if focal else TEAL
            )
            + text(x + 18, y + 38, title, 24, weight=600)
            + lines(x + 18, y + 76, description, 19, 27, fill=MUTED)
        )

    body += box(
        40,
        260,
        210,
        "PDF + schema",
        ["Local document", "Requested fields", "Bounded schema"],
    )
    body += box(
        330,
        270,
        240,
        "Read pages",
        ["Render page images", "Native words + OCR", "Keep source positions"],
    )
    body += box(
        630,
        270,
        240,
        "NuExtract3",
        ["Read requested facts", "Preserve ordered rows", "Retain raw proposals"],
        True,
    )
    body += box(
        930,
        270,
        240,
        "Check sources",
        ["Validate value types", "Find printed evidence", "Withhold ambiguity"],
    )
    body += text(450, 514, "Independent words and coordinates", 18, fill=MUTED)
    body += box(
        630,
        550,
        240,
        "Optional artifact",
        ["Local parameters", "Separate data groups", "Bound to this runtime"],
    )
    body += box(
        930,
        550,
        240,
        "Field confidence",
        ["Experimental estimate", "Or unavailable", "Check completeness"],
        True,
    )
    body += box(
        1280,
        545,
        280,
        "Reviewable JSON",
        [
            "Requested field structure",
            "Evidence + uncertainty",
            "No automatic approval",
        ],
    )
    body += text(
        40,
        775,
        "Training happens separately. Synthetic calibration does not establish production confidence on real suppliers.",
        21,
        fill=MUTED,
    )
    return svg(
        slug,
        "Field-confidence architecture",
        "PDF and schema enter an isolated local worker. Page images feed NuExtract3, independent words support source checks, and a separate fitted artifact estimates field correctness only within its experimental scope.",
        body,
        1600,
        800,
    )


def make_slides(a, c, confidence, art):
    out = []

    def add(title, body, note, subtitle=""):
        number = len(out) + 1
        rendered = slide(f"confidence-slide-{number}", number, title, body, subtitle)
        rendered = rendered.replace(
            "CPU first · self-hosted · evidence before automation",
            "Local GPU experiment · self-hosted · evidence before automation",
        )
        out.append((title, rendered, note))

    add(
        "Can better extraction become trustworthy data?",
        lines(
            96,
            390,
            [
                "A stronger model reads the page directly.",
                "Independent evidence checks challenge its answers.",
                "A separate classifier needs known mistakes to learn from.",
            ],
            43,
            110,
        )
        + text(
            96,
            855,
            "The test is accuracy and useful coverage—not the confidence number alone.",
            34,
            fill=ACCENT,
        ),
        "The third spike tests three separate hypotheses: stronger extraction, useful field confidence, and bounded scalar rereading. It is an experiment, not an approval system.",
    )
    add(
        "One contained workflow",
        art.replace(
            'viewBox="0 0 1600 800"',
            'x="96" y="300" width="1728" height="691.2" viewBox="0 160 1600 640"',
        ),
        "All document processing stays inside the local no-network container. The fitting artifact is prepared separately. The endpoint is unpublished loopback, and unknown completeness always requires review.",
    )
    originals = a["summary"]["originals"]
    add(
        "Same 24 originals. Stronger or weaker recovery?",
        text(96, 390, "CORRECT / REQUESTED VALUES", 24, fill=TEAL, weight=600)
        + lines(
            96,
            480,
            [
                "Baseline grounded: 77 / 486",
                "Layout-semantic grounded: 153 / 486",
                f"NuExtract3 proposals: {originals['proposal']['correct_fields']} / {originals['proposal']['expected_fields']}",
                f"NuExtract3 source-matched: {originals['grounded']['correct_fields']} / {originals['grounded']['expected_fields']}",
            ],
            43,
            100,
        )
        + text(
            96,
            940,
            "Proposals can be wrong. Source matching can withhold correct answers.",
            31,
            fill=ACCENT,
        ),
        "Use the full comparison table for precision, ordered rows, tables and exact documents. These are the same development PDFs, not unseen supplier documents. Proposal and grounded scores answer different questions.",
    )
    artifact = confidence["artifact"]
    if artifact["status"] == "experimental":
        conf_body = lines(
            96,
            390,
            [
                "Fitted on fictional training and calibration groups.",
                f"Held-out synthetic Brier: {confidence['synthetic_test']['all_proposals']['brier']:.4f}",
                f"Public transfer Brier: {confidence['public_transfer']['all_proposals']['brier']:.4f}",
                "Production probabilities remain unavailable.",
            ],
            40,
            105,
        )
        conf_note = "Brier measures probability error, with lower values better. Compare against the constant-prevalence baseline in the report. Public transfer is exploratory; it does not validate consumer acceptance thresholds. Filtering keeps every failed document in extraction denominators."
    else:
        conf_body = lines(
            96,
            390,
            [
                f"{artifact['training_rows']} training proposals; zero labeled errors.",
                f"{artifact['calibration_rows']} calibration proposals; zero labeled errors.",
                "These fixtures were too easy to train an error detector.",
                "Production probabilities remain unavailable.",
            ],
            40,
            105,
        )
        conf_note = (
            artifact["reason"]
            + ". An unavailable fit is a measured feasibility result. The fitting code is tested, but a synthetic dataset with too few error examples cannot establish a useful error classifier."
        )
    add("Confidence needs representative mistakes", conf_body, conf_note)
    changes = {
        key: sum(case["corrections"][key] for case in c["cases"])
        for key in ("changed", "fixed", "regressed")
    }
    add(
        "A second reading can also introduce errors",
        lines(
            96,
            390,
            [
                f"{changes['changed']} scalar proposals changed.",
                f"{changes['fixed']} became correct; {changes['regressed']} became wrong.",
                "Disagreement remains visible and withheld.",
                "Table-cell rereading needs physical-row identity.",
            ],
            40,
            105,
        ),
        "The early fictional smoke exposed harmful rereading based only on an array index. The final arm therefore rereads scalars only, at most four per document. This is a separate correction experiment, not a calibrated confidence improvement.",
    )
    add(
        "Local processing has a precise boundary",
        lines(
            96,
            385,
            [
                "No outbound network in the document worker.",
                "Actual model, OCR and classifier paths audited.",
                "Missing assets fail instead of downloading.",
                "The host, GPU driver and stored results still need controls.",
            ],
            38,
            108,
        ),
        "Read the privacy report and machine-readable audit receipts. Native-call monitoring observes executed paths, while Docker network denial enforces the boundary. It is not whole-host certification, a vulnerability assessment or protection from a malicious administrator.",
    )
    add(
        "What this approach buys—and what it costs",
        text(96, 380, "POTENTIAL VALUE", 25, fill=TEAL, weight=600)
        + lines(
            96,
            450,
            [
                "Flexible requested fields",
                "Locally hosted models",
                "Reviewable evidence",
                "Measurable abstention",
            ],
            35,
            85,
        )
        + text(1010, 380, "REMAINING COST", 25, fill=ACCENT, weight=600)
        + lines(
            1010,
            450,
            [
                "GPU and runtime maintenance",
                "Source / table association",
                "Representative labeled errors",
                "Operational and security work",
            ],
            34,
            85,
        ),
        "A useful extraction gain does not resolve row completeness or production confidence. Judge both precision and coverage, then decide whether real supplier labeling and a supervised pilot are worth funding.",
    )
    add(
        "The next decision should use all three measures",
        lines(
            96,
            390,
            [
                "1. How much requested information is recovered?",
                "2. How much reliable data survives the checks?",
                "3. Can confidence predict errors on unseen suppliers?",
            ],
            42,
            125,
        )
        + text(
            96,
            875,
            "Keep human review until the third question has real-domain evidence.",
            35,
            fill=ACCENT,
        ),
        "The saved reports preserve every case, failure and runtime identity. They let the next spike change one component at a time without rewriting historical truth. No automatic posting or enterprise readiness is claimed.",
    )
    return out


def main():
    art = architecture()
    css = f"body{{margin:0;background:{PAPER};color:{INK};font-family:Geist,sans-serif}}header,footer{{padding:24px 32px}}a{{color:{TEAL}}}.diagram-container{{overflow-x:auto}}svg{{display:block;min-width:1600px;width:100%}}"
    body = (
        '<header><a href="../spike3-comparison.md">Measured comparison</a></header><main class="diagram-container">'
        + art
        + "</main><footer>Local batch architecture. No external fonts or scripts.</footer>"
    )
    (ROOT / "docs/diagrams/08-field-confidence.html").write_text(
        html_page("Field-confidence architecture", body, css), encoding="utf-8"
    )
    report_dir = ROOT / "docs/benchmarks"
    paths = [
        report_dir / f"field-confidence-v2-{suffix}.json"
        for suffix in ("a", "c", "calibration")
    ]
    if not all(path.exists() for path in paths):
        print("Architecture built; slides await completed measurements.")
        return
    a, c, confidence = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    if (
        not a["complete"]
        or not c["complete"]
        or len(a["cases"]) != 34
        or len(c["cases"]) != 34
    ):
        raise ValueError("All 34 attempts are required for the briefing")
    audit = json.loads((ROOT / "docs/security/spike3-runtime-audit.json").read_text())
    if audit["status"] != "complete" or any(
        audit[key]["observation"]["forbidden_initiation_calls"]
        for key in (
            "gpu_inference_reread_classifier",
            "classifier_training",
            "classifier_fit_fixture",
        )
    ):
        raise ValueError("Completed privacy evidence is required for the briefing")
    slides = make_slides(a, c, confidence, art)
    sections = "".join(
        f'<section class="slide{" active" if i == 0 else ""}" aria-label="{i + 1}: {escape(title, quote=True)}" aria-hidden="{"false" if i == 0 else "true"}">{rendered}<template class="speaker-note">{escape(note)}</template></section>'
        for i, (title, rendered, note) in enumerate(slides)
    )
    body = (
        '<div class="deck-viewport"><main class="deck-stage" id="deckStage">'
        + sections
        + "</main></div>"
    )
    body += '<nav class="deck-controls" aria-label="Presentation controls"><button id="prev" aria-label="Previous slide">←</button><span id="count" aria-live="polite"></span><button id="next" aria-label="Next slide">→</button><button id="notesToggle" aria-expanded="false">Notes (N)</button><button id="editToggle" aria-pressed="false">Edit (E)</button><button id="save">Save HTML</button><button id="full">Full screen</button></nav>'
    body += '<aside id="notes" hidden aria-label="Speaker notes"><h2>Speaker notes</h2><p id="noteText"></p><a href="../spike3-comparison.md">Measured report</a></aside><noscript><p class="no-script">Enable JavaScript for navigation, or print to read all slides.</p></noscript>'
    css = (HERE / "viewport-base.css").read_text(encoding="utf-8") + (
        HERE / "deck.css"
    ).read_text(encoding="utf-8")
    script = (
        "<script>\n" + (HERE / "deck.js").read_text(encoding="utf-8") + "\n</script>"
    )
    (HERE / "confidence.html").write_text(
        html_page("Document extraction | Field confidence", body, css, script),
        encoding="utf-8",
    )
    (HERE / "confidence-notes.md").write_text(
        "# Field-confidence speaker notes\n\n"
        + "\n\n".join(
            f"## {i + 1}. {title}\n\n{note}"
            for i, (title, _, note) in enumerate(slides)
        )
        + "\n",
        encoding="utf-8",
    )
    preview = ROOT / "artifacts/presentation-preview"
    preview.mkdir(exist_ok=True)
    for i, (_, rendered, _) in enumerate(slides):
        (preview / f"confidence-{i + 1:02}.svg").write_text(rendered, encoding="utf-8")
    (preview / "confidence-architecture.svg").write_text(art, encoding="utf-8")
    print("Built architecture and eight measured slides.")


if __name__ == "__main__":
    main()
