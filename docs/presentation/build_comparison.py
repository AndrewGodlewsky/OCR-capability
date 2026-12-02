"""Build the offline comparison briefing from the completed, committed measurements."""

import json
from html import escape
from pathlib import Path

from build import (
    ACCENT,
    INK,
    MUTED,
    PAPER,
    RULE,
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
    slug = "layout-semantic"
    body = text(
        32, 64, "From a business PDF to reviewable data", 48, family="Instrument Serif"
    )
    body += text(
        32,
        116,
        "Local CPU processing. Caller-defined fields. Physical row identity.",
        24,
        fill=MUTED,
    )
    body += rect(276, 208, 280, 392, PAPER, TEAL, "8 6")
    body += rect(576, 208, 368, 392, PAPER, TEAL, "8 6")
    body += text(296, 244, "1 · PARSER CONTAINER", 18, fill=TEAL, weight=600)
    body += text(596, 244, "2 · MODEL CONTAINER", 18, fill=TEAL, weight=600)
    for path in [
        "M 240 372 H 296",
        "M 536 332 H 596",
        "M 760 396 V 440",
        "M 924 504 H 984",
    ]:
        body += arrow(slug, path)

    def box(x, y, w, h, title, description, focal=False):
        return (
            rect(x, y, w, h, "#f5e9e1" if focal else "white", ACCENT if focal else TEAL)
            + text(x + 20, y + 40, title, 25, weight=600)
            + lines(x + 20, y + 76, description, 20, 28, fill=MUTED)
        )

    body += box(
        32,
        284,
        208,
        176,
        "PDF + schema",
        ["Local files", "Your field names", "Field types"],
    )
    body += box(
        296,
        284,
        240,
        176,
        "Read the page",
        ["Docling + OCR", "Words + positions", "Tables + cell IDs"],
    )
    body += box(
        596,
        268,
        328,
        128,
        "Assign meaning",
        ["NuExtract maps fields", "Fixed source-row keys"],
        True,
    )
    body += box(
        596,
        440,
        328,
        128,
        "Check evidence",
        ["Validate types and quotes", "Hold uncertain facts"],
    )
    body += box(
        984,
        440,
        264,
        128,
        "Review candidate",
        ["Values + evidence", "Unknown confidence"],
        True,
    )
    body += lines(
        296,
        516,
        ["Keep duplicate rows.", "Original page order."],
        20,
        28,
        fill=MUTED,
    )
    body += text(
        32,
        656,
        "Host coordinator: 4 CPUs · 6 GiB · one 600-second deadline · local files between stages",
        22,
        fill=INK,
    )
    body += text(
        32,
        696,
        "Both containers: network none · read-only inputs · no published ports. Approval payload stays null.",
        20,
        fill=MUTED,
    )
    return svg(
        slug,
        "Layout and semantic extraction",
        "Two sequential offline containers map PDF structure into grounded review candidates.",
        body,
        1280,
        720,
    ).replace('orient="auto-start-reverse"', 'orient="auto"')


def table_rows(rows):
    body = text(96, 352, "24 ORIGINAL DOCUMENTS", 26, fill=TEAL, weight=600)
    body += text(1000, 352, "BASELINE", 26, fill=MUTED, weight=600)
    body += text(1400, 352, "LAYOUT + MODEL", 26, fill=ACCENT, weight=600)
    for index, (label, old, new) in enumerate(rows):
        y = 444 + index * 100
        body += rect(96, y + 26, 1728, 1, RULE, RULE, radius=0)
        body += text(96, y, label, 38)
        body += text(1000, y, old, 44, fill=MUTED)
        body += text(1400, y, new, 44, fill=ACCENT, weight=600)
    return body


def make_slides(report, art):
    originals = report["summary"]["originals"]
    old, new = originals["baseline"], originals["grounded"]
    variants = report["summary"]["variants"]
    failures = sum(
        n for status, n in new["statuses"].items() if status != "review_required"
    )
    out = []

    def add(title, body, note, subtitle=""):
        out.append(
            (
                title,
                slide(
                    f"comparison-{len(out) + 1}", len(out) + 1, title, body, subtitle
                ),
                note,
            )
        )

    add(
        "Two local approaches. The same documents.",
        text(
            96,
            460,
            "24 originals + 10 controlled variants",
            70,
            family="Instrument Serif",
        )
        + lines(
            100,
            588,
            [
                "Invoices, packing lists and shipping documents.",
                "Frozen answers. CPU execution. Failures included.",
            ],
            42,
            70,
        )
        + text(
            100,
            844,
            "A development comparison — not unseen-supplier validation.",
            34,
            fill=MUTED,
        ),
        "This compares the complete Docling/NuExtract batch path with preserved historical baseline predictions. The 34 cases were already observed during development. Variants reuse four originals; they are not ten independent new documents.",
    )
    add(
        "What the new approach recovered.",
        table_rows(
            [
                (
                    "Correct requested values",
                    f"{old['correct_fields']} / {old['expected_fields']}",
                    f"{new['correct_fields']} / {new['expected_fields']}",
                ),
                (
                    "Correct header fields",
                    f"{old['scalar_correct']} / {old['scalar_expected']}",
                    f"{new['scalar_correct']} / {new['scalar_expected']}",
                ),
                (
                    "Complete, correctly ordered rows",
                    f"{old['correct_ordered_rows']} / {old['expected_rows']}",
                    f"{new['correct_ordered_rows']} / {new['expected_rows']}",
                ),
                (
                    "Fully correct document candidates",
                    f"{old['exact_candidates']} / 24",
                    f"{new['exact_candidates']} / 24",
                ),
                ("Runtime failures / timeouts", "0 / 24", f"{failures} / 24"),
            ]
        ),
        "Primary results use grounded data, including all failures in the denominator. The common scorer counts non-null scalar predictions and checks exact ordered rows. Historical reports remain unchanged.",
    )
    # The inset uses a cropped viewBox to keep the diagram labels legible on the slide.
    inset = art.replace(
        'viewBox="0 0 1280 720"',
        'x="96" y="292" width="1728" height="675" viewBox="0 200 1280 500"',
    )
    add(
        "Meaning follows document structure.",
        inset,
        "The host coordinator passes local read-only files between separate parser and model containers. Docling retains physical cells and rows; NuExtract assigns meaning to caller fields; projection validates types and source quotes. No cloud inference is used. The row and role checks do not certify completeness.",
    )
    precision = new["field_precision"]
    add(
        "More output needs evidence, not blind trust.",
        text(
            96,
            446,
            "No answers" if precision is None else f"{precision:.1%}",
            150,
            fill=ACCENT,
            family="Instrument Serif",
        )
        + text(
            96,
            520,
            "No values returned; precision is undefined"
            if precision is None
            else "of returned values were correct on the originals",
            40,
        )
        + lines(
            96,
            666,
            [
                f"{new['wrong_fields']} wrong values and {new['extra_fields']} extra values remained.",
                "Evidence points to a source; the business role still needs checking.",
                "Every document still requires review; confidence stays unknown.",
            ],
            38,
            66,
        ),
        "Precision includes extras in its denominator. Grounding cannot prove that the selected supplier, amount or row is the right business fact. No field score is represented as a calibrated probability and no automatic payload is published.",
    )
    vo, vn = variants["baseline"], variants["grounded"]
    add(
        "Scans and transformations remain a separate test.",
        text(
            96,
            424,
            "10 derivatives · 4 source documents",
            64,
            family="Instrument Serif",
        )
        + text(
            96,
            564,
            f"Baseline: {vo['correct_fields']} / {vo['expected_fields']} values",
            48,
            fill=MUTED,
        )
        + text(
            96,
            654,
            f"Layout + model: {vn['correct_fields']} / {vn['expected_fields']} values",
            48,
            fill=ACCENT,
        )
        + lines(
            96,
            796,
            [
                "Scans, blur, rotation and an isolated packet page.",
                "These correlated variants do not increase the independent sample size.",
            ],
            32,
            54,
        ),
        "Keep derivative scores separate from the original-document score. The original frozen variant bytes and labels are unchanged. Do not present this as 34 independent supplier layouts.",
    )
    all_new = report["summary"]["all"]["grounded"]
    add(
        "Local processing has a measurable cost.",
        text(
            96,
            448,
            f"{all_new['wall_seconds_median']:.0f} seconds",
            110,
            family="Instrument Serif",
        )
        + text(
            100,
            520,
            "median document time, including cold startup and failures",
            36,
            fill=MUTED,
        )
        + lines(
            100,
            668,
            [
                "Four CPU cores · 6 GiB memory ceiling · ten-minute deadline",
                "Historical Windows timings are not a controlled speed comparison.",
                "Review effort and return on investment have not been measured.",
            ],
            38,
            68,
        ),
        "The run uses fresh sequential Linux containers and includes parser/model initialization. Baseline historical timings used native Windows, a different deadline and resource boundary. No speedup claim is justified. Missing peak measurements on killed jobs remain unknown, not zero.",
    )
    add(
        "Documents stay inside the contained runtime.",
        lines(
            96,
            420,
            [
                "No hosted document or inference API.",
                "No external interface or published model port.",
                "Zero external initiations observed in the two audited workloads.",
            ],
            42,
            90,
        )
        + lines(
            96,
            790,
            [
                "Deliberate external probes were blocked.",
                "This verifies the observed containers, not every program on the PC.",
            ],
            34,
            56,
            fill=MUTED,
        ),
        "Source inventories were checked inside both audit images. Native system calls and descendants were traced for a mixed fictional PDF and full-schema model extraction. The namespace blocked a deliberate external probe. Setup downloads, host telemetry, browser extensions, backups and future inputs are separate boundaries.",
    )
    add(
        "The next gate is an independently tested pilot.",
        lines(
            96,
            420,
            [
                "Improve table coverage and packet selection on known failures.",
                "Freeze the approach, then test unseen supplier layouts.",
                "Measure review time and calibrate confidence on separate data.",
            ],
            42,
            96,
        )
        + text(
            96,
            848,
            "Keep human approval. Do not turn this spike into automatic posting.",
            36,
            fill=ACCENT,
        ),
        "The experiment answers feasibility questions, not enterprise readiness. Alternative table readers and direct-image models remain comparisons to run. A supervised pilot also needs a correction workflow, authorized customer documents, agreed critical-field tolerances and operational/security review.",
    )
    return out


def main():
    art = architecture()
    css = f"body{{margin:0;background:{PAPER};color:{INK};font-family:Geist,sans-serif}}header,footer{{padding:24px 32px}}a{{color:{TEAL}}}.diagram-container{{overflow-x:auto}}svg{{display:block;min-width:1280px;width:100%}}"
    body = '<header><a href="../spike2-comparison.md">Comparison report</a> · <a href="../presentation/README.md">Presenter guide</a></header>'
    body += '<main><div class="diagram-container">' + art + "</div></main>"
    body += "<footer>December 2026 · Experimental batch architecture. No external fonts or scripts.</footer>"
    (ROOT / "docs/diagrams/07-layout-semantic.html").write_text(
        html_page("Layout and semantic extraction", body, css), encoding="utf-8"
    )
    report_path = ROOT / "docs/benchmarks/layout-semantic-v2.json"
    if not report_path.exists():
        print("Built architecture; comparison slides await completed report.")
        return
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if not report["complete"] or len(report["cases"]) != 34:
        raise ValueError("comparison slides require all 34 attempted cases")
    audit = json.loads(
        (ROOT / "docs/security/spike2-full-runtime-audit.json").read_text()
    )
    if any(
        r["observation"]["forbidden_initiation_calls"]
        or r["observation"]["workload_exit_code"]
        for r in audit.values()
    ):
        raise ValueError("privacy statement requires passing recorded workloads")
    slides = make_slides(report, art)
    sections = "".join(
        f'<section class="slide{" active" if i == 0 else ""}" aria-label="{i + 1}: {escape(title, quote=True)}" aria-hidden="{"false" if i == 0 else "true"}">{art}<template class="speaker-note">{escape(note)}</template></section>'
        for i, (title, art, note) in enumerate(slides)
    )
    body = (
        '<div class="deck-viewport"><main class="deck-stage" id="deckStage">'
        + sections
        + "</main></div>"
    )
    body += '<nav class="deck-controls" aria-label="Presentation controls"><button id="prev" aria-label="Previous slide">←</button><span id="count" aria-live="polite"></span><button id="next" aria-label="Next slide">→</button><button id="notesToggle" aria-expanded="false">Notes (N)</button><button id="editToggle" aria-pressed="false">Edit (E)</button><button id="save">Save HTML</button><button id="full">Full screen</button></nav>'
    body += '<aside id="notes" hidden aria-label="Speaker notes"><h2>Speaker notes</h2><p id="noteText"></p><a href="../spike2-comparison.md">Measured report and method</a></aside><noscript><p class="no-script">Enable JavaScript for navigation, or print to read all slides.</p></noscript>'
    css = (HERE / "viewport-base.css").read_text() + (HERE / "deck.css").read_text()
    script = (
        "<script>\n" + (HERE / "deck.js").read_text(encoding="utf-8") + "\n</script>"
    )
    (HERE / "comparison.html").write_text(
        html_page("Document extraction | Spike comparison", body, css, script),
        encoding="utf-8",
    )
    notes = (
        "# Comparison speaker notes\n\n"
        + "\n\n".join(
            f"## {i + 1}. {title}\n\n{note}"
            for i, (title, _, note) in enumerate(slides)
        )
        + "\n"
    )
    (HERE / "comparison-notes.md").write_text(notes, encoding="utf-8")
    print(
        f"Built comparison architecture and {len(slides)} slides from completed measurements."
    )


if __name__ == "__main__":
    main()
