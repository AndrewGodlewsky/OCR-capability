"""Build the offline Azure proposal, management deck and three architecture views."""

import json
import re
import textwrap
from html import escape
from pathlib import Path
from urllib.parse import urljoin

from build import ACCENT, INK, MUTED, PAPER, TEAL, arrow, html_page, lines, rect, svg, text

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "docs/azure"
PREVIEW = ROOT / "artifacts/azure-preview"

SOURCES = [
    (
        "Azure Content Understanding overview",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/overview",
    ),
    (
        "Model deployment configuration",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/models-deployments",
    ),
    (
        "Analyzer and field schema reference",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/analyzer-reference",
    ),
    (
        "Service limits and supported models",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/service-limits",
    ),
    (
        "Content Understanding data, privacy and security",
        "https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/content-understanding/data-privacy",
    ),
    (
        "Privacy for models sold by Azure",
        "https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/openai/data-privacy",
    ),
    (
        "Asynchronous request-reply pattern",
        "https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply",
    ),
    (
        "Service Bus network security",
        "https://learn.microsoft.com/en-us/azure/service-bus-messaging/network-security",
    ),
    (
        "Container Apps private endpoints",
        "https://learn.microsoft.com/en-us/azure/container-apps/how-to-use-private-endpoint",
    ),
    (
        "Content Understanding best practices",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/best-practices",
    ),
    (
        "Secure Content Understanding communications",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/concepts/secure-communications",
    ),
    (
        "Cross-resource model capacity",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/how-to/bring-your-own-cross-resource-capacity",
    ),
    (
        "Foundry customer-managed-key coverage",
        "https://learn.microsoft.com/en-us/azure/foundry/concepts/customer-managed-keys",
    ),
    (
        "Delete Result REST contract",
        "https://learn.microsoft.com/en-us/rest/api/contentunderstanding/content-analyzers/delete-result?view=rest-contentunderstanding-2025-11-01",
    ),
    (
        "Content Understanding regions",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/language-region-support",
    ),
    (
        "Analyze Binary REST contract",
        "https://learn.microsoft.com/en-us/rest/api/contentunderstanding/content-analyzers/analyze-binary?view=rest-contentunderstanding-2025-11-01",
    ),
    (
        "Content Understanding pricing explanation",
        "https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/pricing-explainer",
    ),
    (
        "Azure Retail Prices API",
        "https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices",
    ),
]

SOURCES.append(
    (
        "Azure Storage private endpoints",
        "https://learn.microsoft.com/en-us/azure/storage/common/storage-private-endpoints",
    )
)

INPUTS = [
    ("pages", "Pages per month", 10000, 0, 1000000000, 1000),
    ("inputTokens", "Total input tokens per page", 10000, 0, 10000000, 500),
    ("outputTokens", "Total output tokens per page", 2000, 0, 10000000, 100),
    ("inputRate", "Input USD / million tokens", 1.925, 0, 10000, 0.001),
    ("outputRate", "Output USD / million tokens", 15.4, 0, 10000, 0.01),
    ("extractionRate", "Layout USD / 1,000 pages", 5, 0, 10000, 0.1),
    ("contextRate", "Context USD / 1,000 pages", 1, 0, 10000, 0.1),
    ("retryPercent", "Equivalent full reprocessing %", 10, 0, 1000, 1),
    ("platform", "Platform USD / month", 1500, 0, 10000000, 100),
    ("pagesPerDocument", "Average pages per document", 4, 0.1, 2000, 0.1),
    ("reviewPercent", "Documents needing review %", 20, 0, 100, 1),
    ("reviewMinutes", "Review minutes per document", 3, 0, 10000, 0.5),
    ("reviewerRate", "Loaded reviewer USD / hour", 40, 0, 10000, 1),
]


def paragraph(x, y, value, width=48, size=30, gap=43, fill=INK):
    return lines(x, y, textwrap.wrap(value, width), size, gap, fill=fill)


def box(x, y, w, heading, detail, focal=False, h=160):
    return (
        rect(x, y, w, h, "#f5e9e1" if focal else "white", ACCENT if focal else TEAL)
        + text(x + 20, y + 42, heading, 27, weight=600)
        + lines(x + 20, y + 82, detail, 21, 30, fill=MUTED)
    )


def diagram_frame(slug, title, subtitle, body, foot):
    return svg(
        slug,
        title,
        subtitle,
        text(40, 60, title, 45, family="Instrument Serif")
        + text(40, 112, subtitle, 23, fill=MUTED)
        + body
        + text(40, 754, foot, 20, fill=MUTED),
    )


def diagrams():
    d = {}
    s = "azure-workflow"
    b = rect(520, 160, 1040, 520, "#edf1ed", TEAL, "8 6")
    b += text(544, 192, "PROPOSED AZURE WORKFLOW · LOGICAL SCOPE", 19, fill=TEAL, weight=600)
    for path in [
        "M 400 308 H 580",
        "M 920 308 H 1100",
        "M 1300 388 V 484",
    ]:
        b += arrow(s, path)
    for start, end in [(1100, 920), (580, 400)]:
        b += (
            f'<path d="M {start} 564 H {end}" fill="none" stroke="{MUTED}" stroke-width="3"/>'
            f'<path d="M {end + 24} 552 L {end} 564 L {end + 24} 576 Z" fill="{MUTED}"/>'
        )
    b += box(
        40,
        228,
        360,
        "Submit a request",
        ["PDF or image + JSON Schema", "Authenticated application"],
        h=160,
    )
    b += box(580, 228, 340, "Admit and queue", ["Store bytes privately", "Validate; assign job"])
    b += box(
        1100,
        228,
        400,
        "Content Understanding",
        ["Read fields, rows and sources", "Approved Foundry models"],
        True,
    )
    b += box(
        1100,
        484,
        400,
        "Validate the result",
        ["Schema and business rules", "Page and row coverage"],
    )
    b += box(
        580,
        484,
        340,
        "Apply review policy",
        ["Confidence + evidence", "Gaps or risk need review"],
    )
    b += box(
        40,
        484,
        360,
        "Return traceable JSON",
        ["Values + field metadata", "Approved payload separate"],
    )
    d["workflow"] = diagram_frame(
        s,
        "A durable path from document to decision",
        "Proposed architecture · processing success never means automatic business approval",
        b,
        "Storage and queue back the job; cleanup and content-free telemetry apply across the workflow.",
    )

    s = "azure-security"
    b = rect(320, 196, 560, 400, "#edf1ed", TEAL, "8 6")
    b += text(344, 232, "CUSTOMER VNET · PROPOSED", 20, fill=TEAL, weight=600)
    for path in [
        "M 272 376 H 360",
        "M 568 376 H 640",
        "M 840 340 H 960",
        "M 840 420 H 900 Q 908 420 908 428 V 536 Q 908 544 916 544 H 960",
        "M 1220 340 H 1292",
    ]:
        b += arrow(s, path)
    b += box(40, 296, 232, "Client", ["Entra identity", "Private route"], h=160)
    b += box(360, 296, 208, "API / worker", ["Managed ID", "Tenant checks"], h=160)
    b += box(640, 296, 200, "Endpoints", ["By service", "Private DNS"], h=160)
    b += box(960, 260, 260, "CU service", ["Managed by Azure", "Not in the subnet"], True)
    b += box(1292, 260, 260, "Model capacity", ["Approved geography", "Service hop"])
    b += box(
        960,
        484,
        592,
        "Private storage and queue services",
        [
            "Private data-plane endpoints",
            "Retention, access and keys are explicit",
        ],
        h=136,
    )
    b += text(340, 532, "Target: block public / unauthorized", 22, fill=ACCENT, weight=600)
    b += text(340, 566, "Test ingress, egress and identity.", 21, fill=MUTED)
    d["security"] = diagram_frame(
        s,
        "Private connectivity is one part of the boundary",
        "Managed services sit outside the VNet; their private endpoints provide a controlled access path.",
        b,
        "The CU → model hop, processing geography, abuse monitoring and transient retention need separate approval.",
    )

    s = "azure-confidence"
    b = ""
    xs = [40, 360, 680, 1000]
    for x in xs[:-1]:
        b += arrow(s, f"M {x + 264} 330 H {x + 320}")
    b += box(
        40, 244, 264, "Proposed value", ["Typed field", "Provider score", "Original source"], h=192
    )
    b += box(
        360,
        244,
        264,
        "Evidence check",
        ["Page + field role", "Source match", "Ambiguity recorded"],
        h=192,
    )
    b += box(
        680,
        244,
        264,
        "Business checks",
        ["Original schema", "Totals + IDs", "Rows + coverage"],
        h=192,
    )
    b += box(
        1000,
        244,
        520,
        "Consumer review policy",
        [
            "Thresholds from calibration data",
            "Critical errors and gaps stay visible",
            "Automatic acceptance off during pilot",
        ],
        True,
        h=192,
    )
    b += rect(40, 500, 1480, 156, "#edf1ed", TEAL)
    b += text(64, 548, "Return uncertainty beside the data", 30, weight=600)
    b += lines(
        64,
        594,
        [
            "Provider confidence is not yet a validated probability for our suppliers.",
            "Missing confidence stays null. Unknown completeness cannot be hidden by a high field score.",
        ],
        25,
        38,
    )
    d["confidence"] = diagram_frame(
        s,
        "Confidence informs a decision; it does not make it",
        "Proposed acceptance contract · every accepted scalar needs evidence",
        b,
        "Cloud scores must be evaluated on unseen supplier groups; both saved shipment cases are observed regressions.",
    )
    return d


def frame(number, title, subtitle, body, dark=False):
    fg = PAPER if dark else INK
    muted = "#b9d3d4" if dark else MUTED
    art = rect(0, 0, 1920, 1080, INK if dark else PAPER, INK if dark else PAPER, radius=0)
    art += text(96, 76, "DOCUMENT INTELLIGENCE / AZURE PROPOSAL", 23, fill=muted, weight=600)
    art += text(96, 192, title, 70, fill=fg, family="Instrument Serif")
    art += text(96, 256, subtitle, 29, fill=muted)
    art += body + text(
        96,
        1024,
        "December 2026 · Proposed design · Cloud accuracy and cost remain unmeasured",
        22,
        fill=muted,
    )
    art += text(1756, 1024, f"{number:02d}", 26, fill=fg)
    return svg(f"azure-slide-{number:02d}", title, subtitle, art, 1920, 1080)


def columns(left, left_items, right, right_items):
    b = text(96, 374, left, 40, fill=TEAL, weight=600)
    b += text(1032, 374, right, 40, fill=ACCENT, weight=600)
    for x, items in [(96, left_items), (1032, right_items)]:
        y = 452
        for item in items:
            wrapped = textwrap.wrap(item, 41)
            b += lines(x, y, wrapped, 30, 43)
            y += len(wrapped) * 43 + 32
    return b


def table(headers, rows, widths, y=332, row_height=104):
    b = ""
    x = 96
    for heading, w in zip(headers, widths):
        b += rect(x, y, w, 64, INK, INK, radius=0)
        b += text(x + 18, y + 42, heading, 27, fill=PAPER, weight=600)
        x += w
    for i, row in enumerate(rows):
        x = 96
        top = y + 64 + i * row_height
        for value, w in zip(row, widths):
            b += rect(
                x, top, w, row_height, "white" if i % 2 == 0 else "#edf1ed", "#cad6d6", radius=0
            )
            b += lines(x + 18, top + 42, textwrap.wrap(value, max(12, int((w - 36) / 16))), 27, 36)
            x += w
    return b


def make_slides(d):
    out = []

    def add(title, subtitle, body, note, dark=False):
        n = len(out) + 1
        out.append((title, frame(n, title, subtitle, body, dark), note))

    def visual(title, subtitle, key, note):
        n = len(out) + 1
        art = d[key].replace(
            "<svg xmlns=", '<svg x="80" y="280" width="1760" height="704" xmlns=', 1
        )
        out.append((title, frame(n, title, subtitle, art), note))

    add(
        "Documents in. Decisions supported.",
        "An Azure proposal for structured extraction with evidence and field confidence",
        lines(
            96,
            450,
            [
                "One document.",
                "The JSON your application needs.",
                "A visible reason to trust—or review—each field.",
            ],
            57,
            100,
            fill=PAPER,
            family="Instrument Serif",
        )
        + text(96, 868, "Recommend a controlled Content Understanding pilot.", 37, fill="#b9d3d4"),
        "The ask is a cloud feasibility pilot, not production approval. The original extraction objectives remain: caller-defined structure, per-field uncertainty, source evidence, preserved rows and fair evaluation. No Azure inference or deployment was performed for this proposal.",
        True,
    )
    add(
        "A managed service is a candidate, not proof.",
        "What the local spikes taught us",
        columns(
            "Keep the lessons",
            [
                "Correct-looking JSON can contain wrong business facts.",
                "Source checks can improve precision while losing useful values.",
                "Repeated rows and completeness need their own checks.",
            ],
            "Test the new opportunity",
            [
                "CU combines document reading, fields, grounding and confidence.",
                "Managed capacity reduces GPU operations work.",
                "Our corpus must still prove accuracy, review load and economics.",
            ],
        ),
        "See the frozen local comparison reports. Do not equate cloud availability with improved extraction quality. The two owner-supplied shipments are observed regression groups, not a new holdout. No private values are included in this deck.",
    )
    add(
        "The goals survive the move to Azure.",
        "The data boundary is the deliberate exception",
        table(
            ["Keep", "Adapt for Azure"],
            [
                [
                    "Dynamic document + JSON input",
                    "Versioned schema translation; original validation",
                ],
                [
                    "Per-field confidence and evidence",
                    "Provider score + calibrated scope + review status",
                ],
                ["Fair, repeatable comparisons", "Separate cloud experiment; unchanged labels"],
                ["Sensitive document controls", "Approved cloud geography, identity and retention"],
            ],
            [650, 1078],
        ),
        "The local-only document requirement cannot coexist with managed cloud processing. Leadership/security must authorize the new processing boundary before sensitive files are sent. Existing offline spikes remain unchanged.",
    )
    visual(
        "A durable workflow, not a chat loop.",
        "Queue the work, preserve the evidence, return a reviewable result",
        "workflow",
        "The detailed proposal maps these logical stages to Container Apps, private Blob Storage, Queue Storage or Service Bus Premium, Content Understanding and approved Foundry models. Queue messages contain object references. Our application remains responsible for validation and review.",
    )
    add(
        "Use a small set of services on purpose.",
        "Add enterprise components only when they solve an observed need",
        table(
            ["Core", "Responsibility"],
            [
                ["Entra + Container Apps", "Authenticated API and contained Python workers"],
                [
                    "Blob Storage + private queue",
                    "Documents, durable job state and burst buffering",
                ],
                ["CU + Foundry models", "Read requested fields, sources and confidence"],
                [
                    "Our validation and review code",
                    "Schema, facts, rows, policy and consumer contract",
                ],
                [
                    "Registry + Monitor + key controls",
                    "Repeatable releases, usage and operational oversight",
                ],
            ],
            [650, 1078],
            row_height=94,
        ),
        "API Management, SQL workflow storage, AI Search and agent frameworks are not baseline requirements. Service Bus requires Premium for private endpoints; a Storage Queue pilot needs explicit poison handling and idempotent application state.",
    )
    add(
        "Caller-shaped JSON needs a careful adapter.",
        "CU field schemas are not arbitrary JSON Schema",
        columns(
            "Before analysis",
            [
                "Admit a documented schema subset; reject external references.",
                "Map legal field names back to original JSON Pointers.",
                "Version analyzers by tenant, schema and configuration.",
            ],
            "After analysis",
            [
                "Validate the original constraints and business rules.",
                "Retain nulls, conflicts, ordered rows and raw proposals.",
                "Return separate field metadata; approved payload stays separate.",
            ],
        ),
        "CU currently documents 1,000 named fields, including container fields, but does not implement all JSON Schema assertions. Example-JSON input needs a separate conservative conversion. Nulls can make best-effort output fail a non-nullable schema; report that failure rather than manufacturing a value. See proposal sources 3 and 4.",
    )
    visual(
        "A confidence score is the start of a policy.",
        "Calibrate on separate supplier groups; keep completeness visible",
        "confidence",
        "Provider confidence must not be renamed as a validated correctness probability. Missing scores remain null. During the pilot automatic acceptance is disabled. Consumer thresholds become useful only after measuring error versus coverage on independent data.",
    )
    visual(
        "Private access is not local processing.",
        "Show the network boundary honestly",
        "security",
        "PaaS services are not inside our subnet. Private endpoints are. Validate CU-to-model service connectivity separately, especially when using cross-resource capacity and trusted-service exceptions. Global, Data Zone and regional deployments imply different processing geography. See proposal sources 5, 6, 11, 12 and 13.",
    )
    add(
        "Retention and encryption need precise claims.",
        "Avoid promising zero retention or universal customer-key coverage",
        columns(
            "Known service behavior",
            [
                "CU request data can remain for up to 24 hours.",
                "Delete Result requests cleanup; it is not instant-erasure proof.",
                "GA labeled examples have a separate retention lifecycle.",
            ],
            "Proposed controls",
            [
                "Seven-day application retention for the pilot, subject to approval.",
                "Content-free telemetry; tenant-scoped access.",
                "Review model monitoring: content retention and authorized human access.",
            ],
        ),
        "Seven-day inputs/results and 30-day content-free logs are proposals, not approved policies. Soft deletion, object versions, backups and legal holds need their own schedules. Model abuse monitoring is not equivalent to training use. Do not generalize Azure-hosted model terms to Fireworks or other externally hosted offers.",
    )
    add(
        "Set up the boundary before the experiment.",
        "Infrastructure as code and synthetic checks come first",
        table(
            ["Sequence", "Exit evidence"],
            [
                [
                    "1. Approve geography and data",
                    "Permitted files, retention, owners and spending limits",
                ],
                [
                    "2. Check tenant feasibility",
                    "CU/model region, version, quota and network compatibility",
                ],
                [
                    "3. Provision isolated resources",
                    "Identity, private DNS, storage, queue and worker routes",
                ],
                [
                    "4. Pin models and analyzers",
                    "GA API, defaults, supportedModels and release manifest",
                ],
                [
                    "5. Prove the end-to-end job",
                    "Fictional input, retry tests, deletion and usage receipts",
                ],
            ],
            [710, 1018],
            row_height=94,
        ),
        "Pin API 2025-11-01 for the baseline. GPT-5.2 is a current documented CU recommendation, but the analyzer's supportedModels plus tenant availability control admission. Create and map the exact deployment; do not assume any model/geography combination works. Do not deploy preview features into the baseline silently.",
    )
    add(
        "A restart must not quietly buy another inference.",
        "Operational design is part of cost control",
        columns(
            "Durable state",
            [
                "Persist job ID, schema hash and CU Operation-Location.",
                "Resume polling after worker restarts.",
                "Conditional state updates handle duplicate queue deliveries.",
            ],
            "Bounded failure handling",
            [
                "Backoff, concurrency caps, deadlines and dead-letter handling.",
                "Unknown submission outcome stays explicit.",
                "Cleanup failures and token/page drift trigger alerts.",
            ],
        ),
        "Asynchronous analysis avoids the documented five-page synchronous processing limit. An HTTP timeout before the operation ID is known can leave uncertain submission state; exactly-once external inference is not guaranteed. Queue retries and model retries need separate accounting.",
    )
    add(
        "Make the next result comparable and useful.",
        "Keep known regression data separate from new holdouts",
        table(
            ["Measure", "Decision use"],
            [
                [
                    "Strict values, ordered rows, full documents",
                    "Show gains and failure modes without denominator changes",
                ],
                ["Accepted precision versus coverage", "Set thresholds without hiding omissions"],
                [
                    "Confidence reliability by supplier/field",
                    "Avoid a misleading pooled confidence average",
                ],
                [
                    "Latency, tokens, retries and reviewer time",
                    "Price a usable result rather than one model call",
                ],
                [
                    "Identity, network, deletion and restart tests",
                    "Prove the proposed operating boundary",
                ],
            ],
            [820, 908],
            row_height=94,
        ),
        "Reuse 24 public originals and ten variants as observed development evidence. Use both private shipment cases only after cloud authorization. Acquire a new supplier-separated corpus; keep calibration independent from test. No reference answers enter inference. Initially review every result. Evaluate acceptance only in offline shadow mode using calibration-frozen thresholds, and reserve fresh final holdouts for materially revised candidates.",
    )
    add(
        "The bill has four parts.",
        "Verified rates + explicit workload assumptions",
        text(96, 414, "$6", 126, fill=TEAL, family="Instrument Serif")
        + lines(96, 496, ["per 1,000 pages", "layout + standard context"], 31, 48)
        + text(660, 414, "$1.925 / $15.40", 70, fill=TEAL, family="Instrument Serif")
        + lines(
            660,
            486,
            ["per million input / output tokens", "GPT-5.2 US Data Zone list rates"],
            30,
            48,
        )
        + rect(96, 666, 1728, 224, "#edf1ed", TEAL)
        + text(128, 724, "Then add platform allocation and human review.", 40, weight=600)
        + lines(
            128,
            790,
            [
                "Cloud service combinations still require tenant compatibility checks.",
                "Token/page usage, retries and reviewer effort have not been measured on Azure.",
            ],
            29,
            44,
        ),
        "Rates checked through the official Retail Prices API. Content Understanding async standard extraction is $5/1,000 pages, standard contextualization $1/1,000 pages equivalent, and model tokens are billed separately. The chosen Data Zone rate does not prove deployment support. Training, embeddings and extra operations may add costs. Billed output includes reasoning tokens when applicable, not only visible JSON.",
    )
    add(
        "Complexity changes the processing budget.",
        "Monthly AI processing only · USD · excludes platform and human review",
        table(
            ["Pages / month", "Low", "Base", "High"],
            [
                ["10,000", "$179.01", "$616.55", "$1,458.00"],
                ["100,000", "$1,790.10", "$6,165.50", "$14,580.00"],
                ["1,000,000", "$17,901.00", "$61,655.00", "$145,800.00"],
            ],
            [480, 416, 416, 416],
            row_height=120,
        )
        + lines(
            96,
            850,
            [
                "Low: 2k / 0.5k tokens + 2% reprocess. Base: 10k / 2k + 10%.",
                "High: 20k / 5k + 20%. Inputs cover all billed model calls per page.",
            ],
            28,
            44,
        ),
        "The owner expects approximately 10,000 pages per month; the larger volumes are growth scenarios. Token and reprocessing estimates remain sensitivity assumptions, not measured cloud results. All use the same GPT-5.2 US Data Zone rates, async CU layout and standard context. At high volume check quotas, service tier pricing and provisioned alternatives. See the proposal calculator and rate-query evidence.",
    )
    add(
        "Reviewer time can dominate the business case.",
        "Expected volume: about 10,000 pages per month",
        text(96, 410, "2,500", 118, fill=TEAL, family="Instrument Serif")
        + text(96, 474, "documents at four pages each", 30)
        + text(1000, 410, "$1,000", 118, fill=ACCENT, family="Instrument Serif")
        + text(1000, 474, "20% reviewed · 3 minutes · $40/hour", 30)
        + rect(96, 594, 1728, 292, "#edf1ed", TEAL)
        + text(128, 656, "Default discussion scenario: $3,116.55 / month", 43, weight=600)
        + lines(
            128,
            726,
            [
                "$616.55 AI processing + $1,500 platform allowance + $1,000 review.",
                "The initial all-review pilot would require $5,000 of reviewer time",
                "at the same volume and timing assumptions.",
            ],
            30,
            48,
        ),
        "The calculator defaults describe a future review scenario, not demonstrated automation. The pilot starts with all results reviewed. Platform allowance is an estimate, not a priced bill of materials; new hub networking, firewalls, API gateway and multi-region costs are excluded. Review costs scale by documents, not model retries.",
    )
    add(
        "Deliver in phases with an exit decision.",
        "Planning estimate: roughly 7–8 weeks, subject to approvals and capacity",
        table(
            ["Phase", "Scope", "Exit"],
            [
                [
                    "0 · ~1 week",
                    "Boundary and tenant feasibility",
                    "Approved, provisionable design",
                ],
                ["1 · ~2 weeks", "Working cloud spike", "Fictional end-to-end proof"],
                ["2 · ~2 weeks", "Comparative evaluation", "Quality and cost evidence"],
                ["3 · ~2–3 weeks", "Controlled operational pilot", "Readiness decision"],
            ],
            [340, 694, 694],
            row_height=115,
        ),
        "Assumes two engineers with part-time platform/security and a domain reviewer. Data approvals, procurement, labeling and capacity can extend the calendar. Illustrative total team effort is 500–900 hours; at $100–$150 loaded hourly cost this is $50k–$135k, separate from Azure and review budgets. Fund the first gate before the whole program.",
    )
    add(
        "Keep credible alternatives available.",
        "The simplest passing approach wins",
        table(
            ["Approach", "Why consider it", "What we still own"],
            [
                [
                    "Content Understanding",
                    "Integrated fields, grounding, confidence",
                    "Adapter, policy, evaluation",
                ],
                [
                    "Document Intelligence + model",
                    "Explicit OCR/layout; prebuilt invoices",
                    "More evidence and mapping work",
                ],
                [
                    "NuExtract3 on Azure GPU",
                    "Retain model and serving control",
                    "GPU ops and existing limitations",
                ],
                [
                    "Continue locally",
                    "Original local-only data boundary",
                    "Hardware and extraction engineering",
                ],
            ],
            [510, 690, 528],
            row_height=115,
        ),
        "PaddleOCR through Fireworks is excluded from the proposed Microsoft-only baseline because its terms send data outside Microsoft, and the documented offering has substantial provisioned capacity requirements. These alternatives require independent experiment identities and unchanged scoring.",
    )
    add(
        "The risks have owners and tests.",
        "Avoid exchanging local limitations for hidden cloud assumptions",
        columns(
            "Quality and cost",
            [
                "Wrong or missing facts → supplier holdout and row-completeness tests.",
                "Unreliable confidence → calibration and review gates.",
                "Token and retry growth → usage receipts, budgets and caps.",
            ],
            "Security and operations",
            [
                "Residency or retention mismatch → policy approval before uploads.",
                "Capacity or version changes → canary tests and rollback.",
                "Private-route assumptions → explicit network and identity checks.",
            ],
        ),
        "The proposal does not claim end-to-end CMK coverage or zero retention. Same-resource model deployments simplify the initial setup; cross-resource trusted-service paths require additional review. No production acceptance threshold is chosen without business tolerance and evidence.",
    )
    add(
        "Approve a bounded pilot—not a production claim.",
        "The next investment should buy a clear decision",
        lines(
            96,
            418,
            [
                "Approve permitted data and processing geography.",
                "Fund Phase 0–1 and a bounded Azure experiment.",
                "Require measured quality, review effort and total cost.",
                "Proceed only if the evidence supports the business case.",
            ],
            43,
            105,
        )
        + text(
            96,
            916,
            "Suggested Azure experiment ceiling: $2,000; engineering funded separately.",
            32,
            fill=TEAL,
        ),
        "The $2,000 proposal caps the experiment at 10,000 total pages over three weeks using a modest Storage Queue foundation and existing corporate networking. Base processing plus three weeks of a $500/month platform allowance is about $992 before extras. Engineering and reviewer time are separate. This is a proposed cloud-spend gate, not a guaranteed total or approval already given. Azure budget alerts are not hard stops; implement application quotas and manual operational controls. No resources were created for this proposal.",
    )
    add(
        "The proposal is ready to inspect and challenge.",
        "Evidence, assumptions and setup detail travel with the presentation",
        columns(
            "Read next",
            [
                "proposal.html: complete architecture, setup and security plan.",
                "Local calculator: adjust tokens, volume, platform and review.",
                "Research notes: primary sources and reproducible price queries.",
            ],
            "Still to establish",
            [
                "Actual Azure accuracy and token usage on approved documents.",
                "Tenant model capacity, network routes and CMK scope.",
                "Business risk tolerance, retention and review staffing.",
            ],
        ),
        "Open proposal.html for the full source list. All fonts and scripts are embedded; the files make no automatic network requests. Source links navigate only when selected. The diagrams and slide artwork were checked offline; browser and print review are documented separately in the README.",
    )
    return out


def cost_table():
    rows = ""
    for pages in [10000, 100000, 1000000]:
        cells = [f"{pages:,}"]
        for tokens_in, tokens_out, retry in [
            (2000, 500, 0.02),
            (10000, 2000, 0.1),
            (20000, 5000, 0.2),
        ]:
            value = pages * (1 + retry) * (0.006 + (tokens_in * 1.925 + tokens_out * 15.4) / 1e6)
            cells.append(f"${value:,.2f}")
        rows += "<tr>" + "".join(f"<td>{v}</td>" for v in cells) + "</tr>"
    return (
        '<div class="table-scroll"><table><thead><tr><th>Pages / month</th><th>Low: 2k in / 500 out; 2% reprocess</th><th>Base: 10k / 2k; 10%</th><th>High: 20k / 5k; 20%</th></tr></thead><tbody>'
        + rows
        + "</tbody></table></div>"
    )


def main():
    OUT.mkdir(exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    d = diagrams()
    body = (OUT / "proposal-body.html").read_text(encoding="utf-8")
    for key, art in d.items():
        body = body.replace(
            f"<!-- DIAGRAM:{key} -->", '<div class="diagram-container">' + art + "</div>"
        )
        (PREVIEW / f"{key}.svg").write_text(art, encoding="utf-8")
        standalone = (
            '<header class="topbar"><a href="proposal.html">Full proposal</a><a href="presentation.html">Management slides</a></header><main><div class="diagram-container">'
            + art
            + "</div></main>"
        )
        (OUT / f"{key}.html").write_text(
            html_page(
                "Azure | " + key, standalone, (OUT / "proposal.css").read_text(encoding="utf-8")
            ),
            encoding="utf-8",
        )
    body = body.replace("<!-- COST_TABLE -->", cost_table())
    body = body.replace(
        "<!-- COST_INPUTS -->",
        "".join(
            f'<label>{label}<input name="{name}" type="number" value="{value}" min="{minimum}" max="{maximum}" step="{step}" required></label>'
            for name, label, value, minimum, maximum, step in INPUTS
        ),
    )
    body = body.replace(
        "<!-- SOURCES -->",
        "".join(
            f'<li id="s{i}"><a href="{escape(url, quote=True)}">{escape(title)}</a></li>'
            for i, (title, url) in enumerate(SOURCES, 1)
        ),
    )
    script = (
        "<script>\n"
        + (OUT / "cost-model.js").read_text(encoding="utf-8")
        + "\n"
        + (OUT / "proposal.js").read_text(encoding="utf-8")
        + "\n</script>"
    )
    (OUT / "proposal.html").write_text(
        html_page(
            "Document intelligence | Azure proposal",
            body,
            (OUT / "proposal.css").read_text(encoding="utf-8"),
            script,
        ),
        encoding="utf-8",
    )
    root_proposal = re.sub(
        r'href="([^"#][^"]*)"',
        lambda match: f'href="{urljoin("docs/azure/", match[1])}"',
        (OUT / "proposal.html").read_text(encoding="utf-8"),
    )
    (ROOT / "proposal.html").write_text(root_proposal, encoding="utf-8")
    slides = make_slides(d)
    sections = "".join(
        f'<section class="slide{" active" if i == 0 else ""}" aria-label="{i + 1}: {escape(title, quote=True)}" aria-hidden="{"false" if i == 0 else "true"}">{art}<template class="speaker-note">{escape(note)}</template></section>'
        for i, (title, art, note) in enumerate(slides)
    )
    deck = (
        '<div class="deck-viewport"><main class="deck-stage" id="deckStage">'
        + sections
        + "</main></div>"
    )
    deck += '<nav class="deck-controls" aria-label="Presentation controls"><button id="prev" aria-label="Previous slide">←</button><span id="count" aria-live="polite"></span><button id="next" aria-label="Next slide">→</button><button id="notesToggle" aria-expanded="false">Notes (N)</button><button id="editToggle" aria-pressed="false">Edit (E)</button><button id="save">Save HTML</button><button id="full">Full screen</button></nav>'
    deck += '<aside id="notes" hidden aria-label="Speaker notes"><h2>Speaker notes</h2><p id="noteText"></p><a href="proposal.html">Full proposal and sources</a></aside><noscript><p class="no-script">Enable JavaScript to navigate, or print to read all slides.</p></noscript>'
    css = (HERE / "viewport-base.css").read_text(encoding="utf-8") + (HERE / "deck.css").read_text(
        encoding="utf-8"
    )
    (OUT / "presentation.html").write_text(
        html_page(
            "Document intelligence | Azure management proposal",
            deck,
            css,
            "<script>\n" + (HERE / "deck.js").read_text(encoding="utf-8") + "\n</script>",
        ),
        encoding="utf-8",
    )
    (OUT / "speaker-notes.md").write_text(
        "# Azure proposal speaker notes\n\n[Full proposal](proposal.html) · [Sources and assumptions](proposal.html#sources)\n\n"
        + "\n\n".join(f"## {i + 1}. {title}\n\n{note}" for i, (title, _, note) in enumerate(slides))
        + "\n",
        encoding="utf-8",
    )
    for i, (_, art, _) in enumerate(slides, 1):
        (PREVIEW / f"slide-{i:02}.svg").write_text(art, encoding="utf-8")
    (PREVIEW / "inventory.json").write_text(
        json.dumps({"slides": len(slides), "diagrams": list(d)}, indent=2), encoding="utf-8"
    )
    print(f"Built Azure proposal, {len(slides)} slides and {len(d)} architecture diagrams.")


if __name__ == "__main__":
    main()
