"""Build the offline management deck and architecture gallery; no browser required."""

import base64
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIAGRAMS = ROOT / "docs/diagrams"
PAPER, INK, TEAL = "#f6f7f3", "#153d4b", "#235e6d"
MUTED, RULE, ACCENT = "#526770", "#cad6d6", "#a4492e"
TINT = "#f5e9e1"


def font_css():
    return "\n".join(
        f"@font-face{{font-family:'{family}';src:url(data:font/ttf;base64,"
        f"{base64.b64encode((HERE / 'fonts' / file).read_bytes()).decode()}) "
        f"format('truetype');font-weight:{weight};font-display:swap;}}"
        for family, file, weight in [
            ("Instrument Serif", "InstrumentSerif-Regular.ttf", "400"),
            ("Geist", "Geist.ttf", "100 900"),
        ]
    )


def text(x, y, value, size=28, fill=INK, weight=400, family="Geist"):
    return (
        f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}">{escape(str(value))}</text>'
    )


def lines(x, y, values, size=28, gap=40, **kwargs):
    return "".join(text(x, y + i * gap, v, size, **kwargs) for i, v in enumerate(values))


def rect(x, y, w, h, fill="white", stroke=RULE, dash="", radius=8):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="2" '
        f'stroke-dasharray="{dash}"/>'
    )


def node(x, y, w, title, body, h=152, focal=False, future=False):
    return (
        rect(
            x,
            y,
            w,
            h,
            TINT if focal else "white",
            ACCENT if focal else TEAL,
            "10 8" if future else "",
        )
        + text(x + 24, y + 48, title, 32, weight=600)
        + lines(x + 24, y + 88, body, 24, 32, fill=MUTED)
    )


def arrow(slug, path, dashed=False):
    return (
        f'<path d="{path}" fill="none" stroke="{MUTED}" stroke-width="3" '
        f'stroke-dasharray="{"9 7" if dashed else ""}" '
        f'marker-end="url(#{slug}-arrow)"/>'
    )


def svg(slug, title, desc, body, w=1600, h=800):
    result = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'role="img" aria-labelledby="{slug}-title {slug}-desc">'
        f'<title id="{slug}-title">{escape(title)}</title>'
        f'<desc id="{slug}-desc">{escape(desc)}</desc>'
        f'<defs><marker id="{slug}-arrow" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{MUTED}"/></marker></defs>'
        + rect(0, 0, w, h, PAPER, PAPER, radius=0)
        + body
        + "</svg>"
    )
    ET.fromstring(result)
    return result


def diagram(slug, title, subtitle, body, foot):
    return svg(
        slug,
        title,
        subtitle,
        text(
            64,
            60,
            "DOCUMENT → JSON  /  " + slug.upper().replace("-", " "),
            20,
            fill=TEAL,
            weight=600,
        )
        + text(64, 128, title, 56, family="Instrument Serif")
        + text(64, 180, subtitle, 26, fill=MUTED)
        + body
        + text(64, 756, foot, 23, fill=MUTED),
    )


def make_diagrams():
    d = {}
    s = "01-overview"
    b = arrow(s, "M 384 312 H 428 Q 440 312 440 324 V 356 Q 440 368 452 368 H 500")
    b += arrow(s, "M 384 552 H 428 Q 440 552 440 540 V 484 Q 440 472 452 472 H 500")
    b += arrow(s, "M 924 420 H 1060")
    b += node(64, 236, 320, "Document", ["PDF in either mode", "Image in best effort"])
    b += node(64, 476, 320, "Requested fields", ["JSON Schema", "or example template¹"])
    b += node(
        500,
        280,
        424,
        "Local extraction service",
        [
            "Read words and page positions",
            "Associate fields and table rows",
            "Attach evidence and uncertainty",
        ],
        280,
        focal=True,
    )
    b += node(
        1060,
        280,
        476,
        "Structured response",
        [
            "Strict: accepted or needs review",
            "Best effort: unapproved values",
            "Caller decides how to use them",
        ],
        280,
    )
    b += text(500, 636, "CPU baseline · Docker · no hosted inference", 28, weight=600)
    d[s] = diagram(
        s,
        "Your document. Your requested data. Local processing.",
        "Implemented workflow; downstream business approval belongs to the consuming application.",
        b,
        "¹ Templates are supported in best-effort mode. Both input forms use a bounded schema subset.",
    )

    s = "02-reading-and-extraction"
    b = arrow(s, "M 324 380 H 352 Q 364 380 364 368 V 316 Q 364 304 376 304 H 408")
    b += arrow(s, "M 324 440 H 352 Q 364 440 364 452 V 540 Q 364 552 376 552 H 408")
    b += arrow(s, "M 708 304 H 732 Q 744 304 744 316 V 364 Q 744 376 756 376 H 788")
    b += arrow(s, "M 708 552 H 752 Q 764 552 764 540 V 452 Q 764 440 776 440 H 788")
    b += arrow(s, "M 1092 376 H 1120 Q 1132 376 1132 364 V 316 Q 1132 304 1144 304 H 1180")
    b += arrow(s, "M 1092 440 H 1120 Q 1132 440 1132 452 V 540 Q 1132 552 1144 552 H 1180", True)
    b += node(64, 332, 260, "Page routing", ["Per PDF page", "Image → OCR"])
    b += node(408, 228, 300, "Native PDF text", ["Text + positions", "pdfplumber"])
    b += node(408, 476, 300, "Local OCR", ["PDFium → RapidOCR", "or direct image OCR"])
    b += node(788, 332, 304, "Page data", ["Words, lines, boxes", "Recognized text"])
    b += node(
        1180,
        228,
        356,
        "Labels and tables",
        ["Explicit label matching", "Column / row geometry"],
        focal=True,
    )
    b += node(1180, 476, 356, "Optional GLiNER2", ["Scalar proposals only", "Local CPU weights"])
    d[s] = diagram(
        s,
        "Reading text is only the first step.",
        "Both extraction paths create candidates; schema checks and response policy follow in view 03.",
        b,
        "Solid: standard path. Dashed: opt-in model path. Any PDF raster image triggers full-page OCR.",
    )

    s = "03-response-policy"
    b = arrow(s, "M 364 412 H 448") + arrow(s, "M 784 412 H 868")
    b += arrow(s, "M 1204 376 H 1232 Q 1244 376 1244 364 V 304 Q 1244 292 1256 292 H 1280")
    b += arrow(s, "M 1204 452 H 1232 Q 1244 452 1244 464 V 556 Q 1244 568 1256 568 H 1280")
    b += node(64, 336, 300, "JSON request", ["Custom field names", "Nested objects / rows"])
    b += node(448, 336, 336, "Field candidates", ["Labels and table cells", "Optional model spans"])
    b += node(
        868,
        304,
        336,
        "Types + evidence",
        ["Check scalar validity", "Preserve source spans", "Expose conflicts"],
        216,
        focal=True,
    )
    b += node(1280, 216, 256, "Strict mode", ["Pass → payload", "Else → review"])
    b += node(1280, 492, 256, "Best effort", ["data + metadata", "payload: null"])
    b += lines(
        64,
        644,
        [
            "Strict: schema and review gates decide publication. OCR and model suggestions require review.",
            "Best effort: highest eligible model score, then valid baseline fallback; unknown values stay null.",
        ],
        25,
        36,
    )
    d[s] = diagram(
        s,
        "A usable candidate is different from an approved payload.",
        "The request chooses the response mode. Best-effort data is always explicitly unapproved.",
        b,
        "Schema validity checks shape and constraints; it does not prove that a fact belongs to the right business field.",
    )

    s = "04-runtime"
    b = rect(408, 216, 1128, 468, "#edf2ef", TEAL, "10 8")
    b += text(
        440, 252, "ONE DOCKER CONTAINER  ·  CPU  ·  NON-ROOT / READ-ONLY FILESYSTEM", 22, weight=600
    )
    b += arrow(s, "M 332 392 H 464") + arrow(s, "M 800 392 H 936")
    b += arrow(s, "M 632 468 V 524") + arrow(s, "M 1204 524 V 468", True)
    b += node(64, 316, 268, "Local client", ["Upload page / API", "HTTP 127.0.0.1:8000"])
    b += node(464, 316, 336, "FastAPI parent ×1", ["Validate and admit", "At most 2 active jobs"])
    b += node(
        936,
        316,
        536,
        "Fresh worker per request",
        ["PDF / OCR / extraction / optional model", "5-minute wall timeout; failures → error"],
        focal=True,
    )
    b += node(
        464, 524, 336, "Temporary files", ["Cleanup on normal exit", "No durable queue"], h=136
    )
    b += node(
        936,
        524,
        536,
        "Local weights: read-only mount",
        ["Verified GLiNER2 base-v1 files", "Downloaded during explicit setup"],
        h=136,
    )
    d[s] = diagram(
        s,
        "One local service, bounded worker processes.",
        "Compose: 4 CPU cores / 4 GB RAM; optional model overlay: 4 CPU cores / 6 GB RAM.",
        b,
        "Kernel firewall blocks new external connections. Local API replies are allowed; host/browser controls remain separate.",
    )

    s = "05-confidence-and-evidence"
    b = arrow(s, "M 548 376 H 692")
    b += rect(64, 252, 484, 352)
    b += text(96, 300, "SOURCE DOCUMENT", 22, fill=TEAL, weight=600)
    b += text(96, 368, "Invoice: INV-00042", 36, family="Instrument Serif")
    b += lines(
        96,
        432,
        [
            "Page 1 · recognized text",
            "Evidence includes text offsets",
            "and page coordinates.",
            "Example is fictional.",
        ],
        26,
        40,
        fill=MUTED,
    )
    b += rect(692, 252, 844, 352, TINT, ACCENT)
    b += text(724, 300, "CALLER-SHAPED DATA + SEPARATE FIELD METADATA", 22, weight=600)
    b += lines(
        724,
        360,
        [
            'data.invoice_id = "INV-00042"',
            "data.due_date = null  →  missing",
            'fields["/invoice_id"]: evidence + alternatives',
            "score: 0.97  ·  kind: model_score  ·  calibrated: false",
        ],
        27,
        54,
    )
    b += lines(
        64,
        660,
        [
            "0.97 is an illustrative model score, not a 97% chance of being correct.",
            "No score means unknown. OCR quality and table completeness are separate signals.",
        ],
        28,
        42,
    )
    d[s] = diagram(
        s,
        "Keep the requested JSON clean. Put uncertainty beside it.",
        "Developers choose their own policy; a score cutoff alone is not evidence of safe automation.",
        b,
        "Objects and arrays have separate status. The spike does not invent confidence for a whole row or document.",
    )

    s = "06-enterprise-direction"
    b = arrow(s, "M 340 380 H 392", True) + arrow(s, "M 652 380 H 704", True)
    b += arrow(s, "M 964 380 H 1016", True) + arrow(s, "M 1276 380 H 1328", True)
    b += node(
        64,
        304,
        276,
        "Secure intake",
        ["SSO / tenant policy", "Network policy"],
        future=True,
    )
    b += node(392, 304, 260, "Durable jobs", ["Retry / dedupe", "Controlled storage"], future=True)
    b += node(
        704,
        304,
        260,
        "Extraction",
        ["Local CPU path", "Improve rows"],
        focal=True,
    )
    b += node(
        1016,
        304,
        260,
        "Review",
        ["Source-page edits", "Calibrated scores"],
        future=True,
    )
    b += node(1328, 304, 208, "Integrate", ["Approved data", "ERP / systems"], future=True)
    b += rect(64, 548, 1472, 116, "white", TEAL, "10 8")
    b += text(96, 596, "Proposed supporting controls", 30, weight=600)
    b += text(
        96,
        636,
        "Audit history · retention · monitoring · access controls · capacity / recovery · distribution license review",
        25,
    )
    d[s] = diagram(
        s,
        "The enterprise product is a separate investment.",
        "Conceptual future architecture. Dashed components and connections are proposed, not implemented.",
        b,
        "Solid extraction core exists today but needs quality improvements. No production SLA, ERP posting or HA is claimed.",
    )
    return d


def slide(slug, number, title, body, subtitle="", dark=False):
    fg = PAPER if dark else INK
    bg = INK if dark else PAPER
    base = rect(0, 0, 1920, 1080, bg, bg, radius=0)
    base += text(
        96,
        74,
        "DOCUMENT → JSON  /  FEASIBILITY SPIKE",
        24,
        fill="#b9d3d4" if dark else TEAL,
        weight=600,
    )
    base += text(96, 196, title, 74, fill=fg, family="Instrument Serif")
    if subtitle:
        base += text(96, 260, subtitle, 30, fill="#b9d3d4" if dark else MUTED)
    base += body + text(
        96,
        1028,
        "CPU first · self-hosted · evidence before automation",
        23,
        fill="#b9d3d4" if dark else MUTED,
    )
    base += text(1750, 1028, f"{number:02d}", 26, fill=fg)
    return svg(slug, title, subtitle or title, base, 1920, 1080)


def make_slides(d):
    out = []

    def add(title, body, notes, subtitle="", dark=False):
        n = len(out) + 1
        out.append((title, slide(f"slide-{n:02d}", n, title, body, subtitle, dark), notes))

    def add_diagram(key, notes):
        title = ET.fromstring(d[key]).find("{http://www.w3.org/2000/svg}title").text
        n = len(out) + 1
        art = d[key].replace(
            "<svg xmlns=", '<svg x="40" y="68" width="1840" height="920" xmlns=', 1
        )
        out.append((title, svg(f"slide-{n:02d}", title, title, art, 1920, 1080), notes))

    add(
        "From business documents to usable data",
        lines(
            96,
            380,
            [
                "Local processing works.",
                "Reliable automation needs",
                "a better understanding of layout.",
            ],
            88,
            112,
            fill=PAPER,
            family="Instrument Serif",
        )
        + text(100, 830, "Management briefing · December 2026", 32, fill="#b9d3d4")
        + text(
            100,
            886,
            "Working spike and measured limits — not a production launch",
            30,
            fill="#b9d3d4",
        ),
        "Lead with the result: we have a working local CPU service and a way to see where it fails. The current method is not ready for unattended business processing. This is a speaking deck; the linked reports carry the detail.",
        dark=True,
    )

    add(
        "The opportunity is simpler data entry.",
        node(
            96,
            360,
            500,
            "Today’s input",
            ["Invoices, packing lists,", "shipping documents", "and scanned pages"],
            240,
        )
        + node(
            708,
            360,
            500,
            "What the caller asks for",
            [
                "Their own fields and names",
                "Nested JSON and item rows",
                "A schema or example template",
            ],
            240,
        )
        + node(
            1320,
            360,
            500,
            "What the caller receives",
            ["Structured values", "Source evidence", "Visible uncertainty"],
            240,
            focal=True,
        )
        + lines(
            96,
            744,
            [
                "The aim: reduce re-keying without quietly introducing wrong facts.",
                "Labor savings and return on investment have not yet been measured.",
            ],
            38,
            62,
        ),
        "The customer supplies both the document and the information they want. Templates describe types, not known answers. Dynamic means custom names within the supported subset, not arbitrary JSON Schema. Business benefit is the hypothesis, not an achieved financial result.",
    )
    add_diagram(
        "01-overview",
        "Explain the service at business level. Strict mode handles PDF plus schema. Best effort adds example templates and single PNG/JPEG input. The caller owns business use and approval; the service does not post to an ERP.",
    )
    add_diagram(
        "02-reading-and-extraction",
        "The same canonical text and geometry feed label/table extraction and optional GLiNER2. Native PDF uses pdfplumber; rendered pages use PDFium and RapidOCR. Any raster content triggers OCR, even a logo. GLiNER2 proposes scalar values; it does not reconstruct item tables. Neither route uses hosted inference.",
    )
    add_diagram(
        "03-response-policy",
        "Two deliberately different contracts. Strict mode publishes payload only after its implemented checks pass. Best effort always has payload null and exposes unapproved data. Source grounding and schema validation are useful checks, but neither guarantees correct business-role assignment. There is no whole-document confidence probability.",
    )
    add_diagram(
        "05-confidence-and-evidence",
        "The invoice example and 0.97 score are illustrative, not a measured result. Field metadata is keyed by JSON Pointer. Missing values can violate the original nonnullable schema; validation issues remain visible. Unscored baseline candidates have unknown confidence. Alternatives and conflicts help a consumer make a policy decision, but cannot guarantee correctness.",
    )
    add_diagram(
        "04-runtime",
        "This diagram is the current deployment, not the future platform. One API parent admits at most two concurrent jobs; each runs in a fresh subprocess. The model profile mounts verified weights read-only and raises memory to 6 GB. A bootstrap installs the kernel output firewall before Python starts, then drops root and all capabilities. API replies and an exact local healthcheck are allowed; other outbound traffic is denied. Temporary job files normally clean up; container tmpfs limits crash retention. Host/browser telemetry and user downloads remain separate. See the privacy audit for measured scope. Native Python does not inherit the container boundary.",
    )

    add(
        "We tested beyond the easy demonstration.",
        text(96, 458, "24", 148, fill=TEAL, family="Instrument Serif")
        + text(96, 526, "public original PDFs", 36)
        + text(708, 458, "486", 148, fill=TEAL, family="Instrument Serif")
        + text(708, 526, "requested leaf values", 36)
        + text(1320, 458, "58", 148, fill=TEAL, family="Instrument Serif")
        + text(1320, 526, "complete ordered rows", 36)
        + lines(
            96,
            688,
            [
                "22 publishers · 102 pages · invoices and logistics documents",
                "10 additional stress variants reuse 4 sources; they are not independent samples.",
                "Mostly publisher demonstrations. Authorized customer holdouts are still needed.",
            ],
            32,
            62,
        ),
        "Truth was visually annotated and independently checked before predictions. The originals include 16 standalone documents, five annotated or duplicate-panel examples and three packets. Most are demonstrations; one is an actual public redacted EPA packet. Original benchmark extraction code was frozen at a9b5ee1, with results published at 0247487. These viewed examples are now development/regression data.",
        "Public sources, audited expected answers, frozen inputs and explicit failure recording.",
    )

    b = text(96, 408, "15.8%", 132, fill=ACCENT, family="Instrument Serif")
    b += text(96, 476, "requested values correct", 34)
    b += rect(96, 536, 1000, 72, "#dde5e3", "#dde5e3", radius=0)
    b += rect(96, 536, 1000 * 77 / 486, 72, TEAL, TEAL, radius=0)
    b += text(96, 660, "77 correct · 101 wrong · 308 missing", 35)
    b += text(96, 718, "54 extra leaf slots were also returned.", 30, fill=MUTED)
    b += text(1240, 420, "0 / 24", 104, fill=ACCENT, family="Instrument Serif")
    b += lines(1240, 488, ["complete correct results", "and 0 approved outputs"], 34, 48)
    b += text(1240, 656, "5 / 58", 84, fill=TEAL, family="Instrument Serif")
    b += text(1240, 714, "complete ordered rows", 32)
    b += text(
        96,
        862,
        "Reviewing everything avoided wrong publication here; it does not prove safe automation.",
        32,
        weight=600,
    )
    add(
        "The baseline is too limited for unattended work.",
        b,
        "The bar uses all 486 requested values as its denominator; it is field recall, not returned-value precision. Precision was 77/232 returned slots, 33.2%, including extra slots and empty-array placeholders under the report’s scoring rules. Exact tables: 1/14. All 24 went to review. Zero wrong approvals at zero coverage is not a safety claim. These are frozen baseline results, not a fresh evaluation of the new response wrapper.",
        "Frozen CPU baseline · 24 public originals · exact-match scoring",
    )

    add(
        "Structure, more than speed, is the bottleneck.",
        rect(96, 340, 800, 484, "#e6efeb", TEAL)
        + text(132, 404, "Where it was strongest", 42, weight=600)
        + lines(
            132,
            484,
            [
                "Regular native digital tables",
                "One invoice: 4 of 4 rows correct",
                "19 of 23 requested values recovered",
                "Some headers were still missing",
            ],
            32,
            68,
        )
        + rect(984, 340, 840, 484, TINT, ACCENT)
        + text(1020, 404, "Where it failed", 42, weight=600)
        + lines(
            1020,
            484,
            [
                "Stacked labels and wrapped rows",
                "Scans, watermarks and pale headers",
                "Multi-document packets",
                "Words readable, field ownership wrong",
            ],
            32,
            68,
        )
        + text(
            96,
            912,
            "A GPU can accelerate computation. It does not fix incorrect row or field association.",
            34,
        ),
        "The stronger example is ExamplePDF. Controlled scanned versions of that invoice fell to 3/23 values and no exact rows. Across ten controlled derivatives, only 20/199 values were recovered, with no exact rows among 27. The 46-page packet took about 142 seconds on the Windows host and found none of the four requested facts. Timing is environment-specific and not a production SLA.",
    )

    add(
        "GLiNER2 finds more fields — with many wrong answers.",
        text(96, 376, "Same 61 scalar fields", 40, weight=600)
        + text(96, 458, "Label baseline", 34)
        + rect(420, 420, 1100 * 7 / 61, 68, TEAL, TEAL, radius=0)
        + text(1580, 466, "7 correct", 34)
        + text(96, 590, "Model top choice", 34)
        + rect(420, 552, 1100 * 25 / 61, 68, TEAL, TEAL, radius=0)
        + rect(420 + 1100 * 25 / 61, 552, 1100 * 36 / 61, 68, ACCENT, ACCENT, radius=0)
        + text(1580, 598, "25 correct", 34)
        + lines(
            96,
            744,
            [
                "Baseline: 7 correct, 0 wrong, 54 missing. Model: 25 correct, 36 wrong.",
                "Useful as a source of review suggestions; no table reconstruction was tested.",
            ],
            34,
            62,
        ),
        "This matched scalar experiment used ten cases: nine originals and the isolated EPA page. The model received the same recognized text and scalar schemas. The chart colors correct values teal and wrong values rust; omitted width represents missing values. Any-correct-in-list was 38/61, which is not success of the top selection. GLiNER2 is an optional proposal component, not the whole document pipeline. The inspected code and model declarations are Apache 2.0; distribution review remains open.",
        "Matched public-example comparison · optional local model · arrays excluded",
    )

    add(
        "A high model score is not a probability.",
        text(96, 444, "0.99", 156, fill=ACCENT, family="Instrument Serif")
        + text(96, 526, "score cutoff", 38)
        + lines(708, 390, ["40 selected fields", "21 correct · 19 wrong"], 58, 86)
        + lines(
            708,
            614,
            ["After excluding detected conflicts:", "15 selected · 14 correct · 1 wrong"],
            38,
            64,
        )
        + text(
            96,
            862,
            "Stricter policy reduces coverage. It did not eliminate errors in this replay.",
            38,
        ),
        "These are results from replaying saved model outputs through the best-effort selection rules on the same observed 61 fields. This is not a new holdout, calibrated confidence, or a fresh end-to-end run of current inference. The runtime now preserves overlap scores and baseline alternatives that old saved raw results cannot fully recover. Do not recommend 0.99 as a production approval threshold. Missing scores are unknown, not zero or one.",
        "Best-effort replay of saved outputs · known examples · not calibration",
    )

    add(
        "The tradeoff is control versus unfinished quality.",
        text(96, 382, "Why keep this approach", 46, fill=TEAL, weight=600)
        + lines(
            96,
            470,
            [
                "Documents stay in our environment",
                "CPU operation and Docker are working",
                "Caller-defined fields and source evidence",
                "Optional model; no hosted inference",
            ],
            33,
            76,
        )
        + text(1000, 382, "What we must own", 46, fill=ACCENT, weight=600)
        + lines(
            1000,
            470,
            [
                "Layout errors and missing / extra rows",
                "Model errors and uncalibrated scores",
                "Human review and operational support",
                "Security and distribution obligations",
            ],
            33,
            76,
        )
        + text(
            96,
            900,
            "Feasible self-hosting is established. Production accuracy and economics are not.",
            38,
        ),
        "Explain both business and engineering obligations. Local control removes hosted document-processing dependency, but our organization owns model maintenance, capacity, security, review workflow and software distribution obligations. Code/model Apache declarations are encouraging, not a blanket legal approval of the appliance. There is no measured ROI or promised cost saving.",
    )
    add_diagram(
        "06-enterprise-direction",
        "Everything dashed is proposed. The existing extraction core would be retained and improved. These are capabilities, not selected infrastructure products. Durable queues, tenant SSO, correction audit trails and ERP posting are absent from the spike. Avoid treating this picture as a funded implementation commitment.",
    )

    add(
        "Fund the next question, not a production rollout.",
        node(
            96,
            356,
            516,
            "1 · Improve layout and rows",
            [
                "Compare a local layout / table parser",
                "Reconstruct complete rows",
                "Add source-page review / correction",
            ],
            256,
            focal=True,
        )
        + node(
            704,
            356,
            516,
            "2 · Test unseen suppliers",
            [
                "Obtain authorized customer samples",
                "Reserve whole layouts for testing",
                "Measure critical fields + review time",
            ],
            256,
        )
        + node(
            1312,
            356,
            516,
            "3 · Decide with evidence",
            [
                "Agree quality / review-cost targets",
                "Evaluate coverage and wrong approvals",
                "Stop, narrow scope, or invest further",
            ],
            256,
        )
        + lines(
            96,
            756,
            [
                "Keep the existing corpus as regression data. Do not tune truth to match predictions.",
                "Only then size the enterprise controls and integration work.",
            ],
            34,
            64,
        ),
        "Recommend a bounded second experiment, not open-ended product development. No timeline, staffing, budget or ROI has been estimated. Agree target tolerances before evaluating new suppliers. If row reconstruction remains poor, narrow scope to simpler documents or reassess the extraction approach. GPU is optional future acceleration, not the default quality fix.",
    )

    add(
        "A useful demo shows success and uncertainty.",
        lines(
            96,
            380,
            [
                "01   Load a native invoice and inspect its JSON + source evidence.",
                "02   Switch to a custom template and show per-field metadata.",
                "03   Load a scan and explain the review outcome.",
                "04   Present the public benchmark before discussing automation.",
            ],
            40,
            116,
        )
        + text(
            96,
            920,
            "Speaker notes (N) contain context. The companion guide links every evidence source.",
            30,
            fill=MUTED,
        ),
        "Run docker compose up --build -d for the baseline, then manually open http://127.0.0.1:8000. The model overlay requires downloaded weights and compose.model.yaml. Use fictional built-in examples in a management demo; do not redistribute public PDF samples without permission. The easy examples demonstrate workflow, not real-world accuracy. End with the bounded next-investment recommendation. No browser visual validation was performed by the agent; SVG artwork was rendered offline.",
    )
    return out


def html_page(title, body, css="", script=""):
    notices = "\n\n".join(
        p.read_text(encoding="utf-8") for p in sorted((HERE / "fonts").glob("*-OFL.txt"))
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{escape(title)}</title><style>{font_css()}\n{css}</style></head>"
        f'<body>{body}<template id="font-licenses">{escape(notices)}</template>{script}</body></html>\n'
    )


def main():
    DIAGRAMS.mkdir(exist_ok=True)
    d = make_diagrams()
    gallery_css = """
    *{box-sizing:border-box}body{margin:0;background:#f6f7f3;color:#153d4b;font-family:Geist,sans-serif}
    header,article,footer{max-width:1680px;margin:auto;padding:32px 40px}h1{font:56px 'Instrument Serif',serif}
    p,li{font-size:20px;line-height:1.6}a{color:#235e6d}nav{display:flex;gap:24px;flex-wrap:wrap}
    .diagram-container{width:100%;overflow-x:auto}svg{width:100%;min-width:1600px;display:block}
    article{border-top:1px solid #cad6d6}h2{font-size:24px}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
    @media print{header nav{display:none}.diagram-container{overflow-x:visible}svg{min-width:0}article{break-inside:avoid}}
    """
    links = []
    for slug, art in d.items():
        title = ET.fromstring(art).find("{http://www.w3.org/2000/svg}title").text
        body = (
            f'<header><h1 class="sr-only">{escape(title)}</h1><nav><a href="index.html">All diagrams</a>'
            '<a href="../presentation/index.html">Management slides</a></nav></header>'
            f'<main><article><div class="diagram-container">{art}</div></article></main>'
            "<footer>December 2026 spike with local-only privacy hardening. Dashed future architecture is proposed. "
            '<a href="../../architecture.md">Architecture details</a></footer>'
        )
        (DIAGRAMS / f"{slug}.html").write_text(
            html_page(title, body, gallery_css), encoding="utf-8"
        )
        links.append(f'<li><a href="{slug}.html">{escape(title)}</a></li>')
    gallery = (
        "<header><h1>Document intelligence, in six views.</h1>"
        "<p>The working local spike, its response contracts, and the separate path to an enterprise product.</p>"
        '<nav><a href="../presentation/index.html">Present the slides</a>'
        '<a href="../presentation/README.md">Presenter guide and sources</a></nav></header>'
        "<main><article><ol>"
        + "".join(links)
        + "</ol></article>"
        + "".join(
            f'<article><div class="diagram-container">{art}</div></article>' for art in d.values()
        )
        + "</main><footer>December 2026 · No cloud fonts, scripts or document calls.</footer>"
    )
    (DIAGRAMS / "index.html").write_text(
        html_page("Architecture gallery", gallery, gallery_css), encoding="utf-8"
    )
    slides = make_slides(d)
    sections = "".join(
        f'<section class="slide{" active" if i == 0 else ""}" aria-label="{i + 1}: {escape(title, quote=True)}" '
        f'aria-hidden="{"false" if i == 0 else "true"}">{art}'
        f'<template class="speaker-note">{escape(note)}</template></section>'
        for i, (title, art, note) in enumerate(slides)
    )
    css = (HERE / "viewport-base.css").read_text(encoding="utf-8") + (HERE / "deck.css").read_text(
        encoding="utf-8"
    )
    body = (
        '<div class="deck-viewport"><main class="deck-stage" id="deckStage">'
        + sections
        + "</main></div>"
        '<nav class="deck-controls" aria-label="Presentation controls">'
        '<button id="prev" aria-label="Previous slide">←</button>'
        '<span id="count" aria-live="polite"></span><button id="next" aria-label="Next slide">→</button>'
        '<button id="notesToggle" aria-expanded="false">Notes (N)</button>'
        '<button id="editToggle" aria-pressed="false">Edit (E)</button>'
        '<button id="save">Save HTML</button><button id="full">Full screen</button></nav>'
        '<aside id="notes" hidden aria-label="Speaker notes"><h2>Speaker notes</h2><p id="noteText"></p>'
        '<a href="README.md">Presenter guide and evidence sources</a></aside>'
        '<noscript><p class="no-script">JavaScript is disabled. Enable it for navigation, or print to read all slides.</p></noscript>'
    )
    script = "<script>\n" + (HERE / "deck.js").read_text(encoding="utf-8") + "\n</script>"
    (HERE / "index.html").write_text(
        html_page("Document → JSON | Management briefing", body, css, script), encoding="utf-8"
    )
    notes = (
        "# Speaker notes\n\n"
        + "\n\n".join(f"## {i + 1}. {title}\n\n{note}" for i, (title, _, note) in enumerate(slides))
        + "\n"
    )
    (HERE / "speaker-notes.md").write_text(notes, encoding="utf-8")
    preview = ROOT / "artifacts/presentation-preview"
    preview.mkdir(parents=True, exist_ok=True)
    for i, (_, art, _) in enumerate(slides):
        (preview / f"slide-{i + 1:02d}.svg").write_text(art, encoding="utf-8")
    print(f"Built {len(d)} diagram pages, gallery, {len(slides)} slides and speaker notes.")


if __name__ == "__main__":
    main()
