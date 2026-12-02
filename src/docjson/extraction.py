"""Conservative label and table extraction; all values retain page-local evidence."""

import math
import re
from datetime import date, datetime
from decimal import Decimal

from jsonschema import Draft202012Validator, FormatChecker

from .schema import kind, pointer


def labels(key, spec, parent=""):
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", key).replace("_", " ")
    result = spec.get("x-labels", []) + [spec.get("title", ""), (parent + " " + name).strip()]
    return sorted({s.strip() for s in result if s.strip()}, key=len, reverse=True)


def label_pattern(label):
    # OCR often drops spaces inside a label; values and evidence remain untouched.
    return r"\s*".join(re.escape(part) for part in label.split())


def normalize(raw, spec):
    raw = raw.strip()
    t = kind(spec)
    if t in ("number", "integer"):
        if not re.fullmatch(r"-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", raw):
            raise ValueError(
                "Expected an unambiguous number (decimal point, optional thousands commas)"
            )
        value = Decimal(raw.replace(",", ""))
        if len(value.as_tuple().digits) > 15:
            raise ValueError("Number exceeds the spike's 15 significant digit limit")
        if t == "integer":
            if value != value.to_integral_value():
                raise ValueError("Expected an integer")
            return int(value)
        number = float(value)
        if not math.isfinite(number) or Decimal(str(number)) != value:
            raise ValueError("Number cannot round-trip through JSON without loss; request a string")
        return number
    if t == "boolean":
        if raw.lower() not in ("true", "false", "yes", "no"):
            raise ValueError("Expected explicit true/false or yes/no")
        return raw.lower() in ("true", "yes")
    if spec.get("format") == "date":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            raise ValueError("Only explicit ISO YYYY-MM-DD dates are normalized")
        date.fromisoformat(raw)
    if spec.get("format") == "date-time":
        datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return raw


def evidence(page, start, end, method):
    words = [w for line in page.lines for w in line.words if w.end > start and w.start < end]
    return {
        "page": page.number,
        "start": start,
        "end": end,
        "text": page.text[start:end],
        "bbox": [
            round(min(w.bbox[0] for w in words) / page.width, 6),
            round(min(w.bbox[1] for w in words) / page.height, 6),
            round(max(w.bbox[2] for w in words) / page.width, 6),
            round(max(w.bbox[3] for w in words) / page.height, 6),
        ],
        "engine": page.engine,
        "method": method,
        "ocr_score": min(w.confidence for w in words) if page.engine == "rapidocr" else None,
    }


def extract(document, schema, *, collect_candidates=False):
    issues = list(document.issues)
    if any(page.engine == "rapidocr" for page in document.pages):
        issues.append(
            {
                "path": "",
                "code": "ocr_requires_review",
                "message": "OCR accuracy is not calibrated; verify the candidate against the PDF",
            }
        )
    sources = {}
    field_candidates = []

    def issue(path, code, message):
        issues.append({"path": path, "code": code, "message": message})

    def assign(raw, spec, path, ev):
        try:
            value = normalize(raw, spec)
        except ValueError as exc:
            issue(path, "invalid_value", str(exc))
            return None
        sources[path] = ev
        return value

    def scalar(key, spec, path, parent):
        matches = []
        for page in document.pages:
            for line in page.lines:
                for label in labels(key, spec, parent):
                    match = re.match(
                        r"^" + label_pattern(label) + r"\s*(?::|#)\s*(.+)$", line.text, re.I
                    )
                    if match:
                        if spec.get("format") != "date-time" and re.search(
                            r"\b[A-Za-z][A-Za-z0-9 _/-]{0,60}\s*[:#]", match.group(1)
                        ):
                            issue(
                                path,
                                "inline_fields",
                                "Multiple labels or unsupported punctuation on one line",
                            )
                            continue
                        start = line.start + match.start(1)
                        matches.append(
                            (
                                match.group(1),
                                evidence(page, start, line.start + match.end(1), "label"),
                            )
                        )
                        break
        if collect_candidates:
            field_candidates.extend({"path": path, "evidence": ev} for _, ev in matches)
        if not matches:
            issue(path, "unresolved", "No explicit labeled value found")
            return None
        if len({m[0] for m in matches}) != 1:
            issue(path, "ambiguous", "Conflicting labeled values found")
            return None
        return assign(matches[0][0], spec, path, matches[0][1])

    def table(key, spec, path):
        properties = spec["items"]["properties"]
        records = []
        found_header = False
        header_pages = set()
        for page in document.pages:
            anchors = None
            for line in page.lines:
                header = []
                header_spans = []
                for col, col_spec in properties.items():
                    for label in labels(col, col_spec):
                        match = re.search(
                            r"(?<!\w)" + label_pattern(label) + r"(?!\w)", line.text, re.I
                        )
                        if match:
                            word = next(w for w in line.words if w.end > line.start + match.start())
                            header.append((word.bbox[0], col))
                            header_spans.append(
                                (line.start + match.start(), line.start + match.end())
                            )
                            break
                if len(header) == len(properties) and len({x for x, _ in header}) == len(header):
                    if any(
                        not any(w.start < end and w.end > start for start, end in header_spans)
                        for w in line.words
                    ):
                        issue(
                            path,
                            "unmapped_columns",
                            "Table has header content outside requested columns; cannot safely assign cells",
                        )
                        return records
                    anchors = sorted(header)
                    found_header = True
                    header_pages.add(page.number)
                    continue
                if anchors is None:
                    continue
                if re.match(r"^(?:sub\s*total|grand total|total|page\s+\d)\b", line.text, re.I):
                    issue(
                        path,
                        "table_boundary",
                        "Summary/footer or ambiguous row boundary requires review",
                    )
                    anchors = None
                    continue
                buckets = {col: [] for _, col in anchors}
                for word in line.words:
                    candidates = [col for x, col in anchors if word.bbox[0] >= x - 10]
                    if candidates:
                        buckets[candidates[-1]].append(word)
                if not any(buckets.values()):
                    continue
                row = {}
                index = len(records)
                if index >= spec["maxItems"]:
                    issue(path, "too_many_rows", "Table exceeds maxItems; no payload published")
                    return records
                for col, col_spec in properties.items():
                    p = pointer(pointer(path, index), col)
                    words = buckets[col]
                    if not words:
                        issue(p, "unresolved_cell", "Missing cell or unsupported wrapped row")
                        continue
                    ev = evidence(page, words[0].start, words[-1].end, "table")
                    value = assign(ev["text"], col_spec, p, ev)
                    if value is not None:
                        row[col] = value
                records.append(row)
        if not found_header or not records:
            issue(path, "unresolved_table", "No complete table header and readable rows found")
        uncovered = [page.number for page in document.pages if page.number not in header_pages]
        if uncovered:
            issue(path, "table_coverage", f"Cannot establish table coverage on pages {uncovered}")
        return records

    def build(node, path="", parent=""):
        result = {}
        for key, spec in node["properties"].items():
            p = pointer(path, key)
            if kind(spec) == "object":
                result[key] = build(spec, p, spec.get("title", key))
            elif kind(spec) == "array":
                result[key] = table(key, spec, p)
            else:
                value = scalar(key, spec, p, parent)
                if value is not None:
                    result[key] = value
        return result

    candidate = build(schema)
    evidence_owners = {}
    for path, ev in sources.items():
        key = (ev["page"], ev["start"], ev["end"])
        if key in evidence_owners:
            issue(
                path,
                "reused_evidence",
                f"Source also assigned to {evidence_owners[key]}; field roles are ambiguous",
            )
        else:
            evidence_owners[key] = path
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for err in validator.iter_errors(candidate):
        path = ""
        for part in err.absolute_path:
            path = pointer(path, part)
        issue(path, "schema_validation", err.message)
    result = {
        "status": "needs_review" if issues else "accepted",
        "payload": None if issues else candidate,
        "candidate": candidate,
        "evidence": sources,
        "issues": issues,
    }
    if collect_candidates:
        result["field_candidates"] = field_candidates
    return result
