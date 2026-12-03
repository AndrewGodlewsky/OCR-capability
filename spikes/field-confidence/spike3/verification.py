"""Source association signals; matching recognized text is not proof of correctness."""

import math
import re
from copy import deepcopy
from decimal import Decimal, InvalidOperation

from jsonschema import Draft202012Validator, FormatChecker

from .legacy_metrics import equal
from .schema import kind, pointer

FEATURES = [
    "source_count",
    "native_match",
    "ocr_match",
    "ocr_score",
    "ocr_score_available",
    "label_overlap",
    "numeric",
    "in_array",
    "length",
    "shared_source",
    "schema_valid",
]


def schema_issues(data, schema):
    return [
        {
            "path": "".join(pointer("", part) for part in error.absolute_path),
            "keyword": error.validator,
        }
        for error in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(data)
    ]


def typed_data(value, schema):
    rejected = []

    def visit(item, spec, path):
        typ = kind(spec)
        if typ == "object":
            source = item if isinstance(item, dict) else {}
            rejected.extend(pointer(path, key) for key in source.keys() - spec["properties"].keys())
            if item is not None and not isinstance(item, dict):
                rejected.append(path)
            return {
                key: visit(source.get(key), child, pointer(path, key))
                for key, child in spec["properties"].items()
            }
        if typ == "array":
            if item is None:
                return []
            if not isinstance(item, list) or len(item) > spec.get("maxItems", 1000):
                rejected.append(path)
                return []
            return [visit(row, spec["items"], pointer(path, i)) for i, row in enumerate(item)]
        if item is None:
            return None
        if not Draft202012Validator(spec, format_checker=FormatChecker()).is_valid(item):
            rejected.append(path)
            return None
        if isinstance(item, float) and not math.isfinite(item):
            rejected.append(path)
            return None
        return item

    return visit(value, schema, ""), rejected


def fields_in(data, spec, path="", in_array=False):
    if kind(spec) == "object":
        for key, child in spec["properties"].items():
            yield from fields_in(data.get(key), child, pointer(path, key), in_array)
    elif kind(spec) == "array":
        for index, row in enumerate(data):
            yield from fields_in(row, spec["items"], pointer(path, index), True)
    else:
        yield path, data, spec, in_array


def set_value(data, path, value):
    parts = [part.replace("~1", "/").replace("~0", "~") for part in path[1:].split("/")]
    for part in parts[:-1]:
        data = data[int(part)] if isinstance(data, list) else data[part]
    data[int(parts[-1]) if isinstance(data, list) else parts[-1]] = value


def text_matches(text, value):
    if isinstance(value, bool):
        return text.lower() == str(value).lower()
    if isinstance(value, (int, float)):
        candidate = text.strip()
        if not re.fullmatch(r"[$€£¥]?\s*-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?", candidate):
            return False
        try:
            return Decimal(re.sub(r"[$€£¥,\s]", "", candidate)) == Decimal(str(value))
        except InvalidOperation:
            return False
    return " ".join(text.split()) == " ".join(str(value).split())


def overlap(a, b):
    intersection = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(
        0, min(a[3], b[3]) - max(a[1], b[1])
    )
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - intersection
    return intersection / area if area else 0


def source_matches(value, document):
    matches = []
    if value is None:
        return matches
    span_size = min(30, len(str(value).split()) + 2)
    for page in document["pages"]:
        for origin, reader in page["readers"].items():
            words = reader["words"]
            for start in range(len(words)):
                for end in range(start + 1, min(len(words), start + span_size) + 1):
                    selected = words[start:end]
                    text = reader["text"][selected[0]["start"] : selected[-1]["end"]]
                    if not text_matches(text, value):
                        continue
                    bbox = [
                        min(w["bbox"][0] for w in selected),
                        min(w["bbox"][1] for w in selected),
                        max(w["bbox"][2] for w in selected),
                        max(w["bbox"][3] for w in selected),
                    ]
                    matches.append(
                        {
                            "page": page["number"],
                            "origin": origin,
                            "text": text,
                            "start": selected[0]["start"],
                            "end": selected[-1]["end"],
                            "bbox": bbox,
                            "ocr_score": min((w.get("ocr_score", 0) for w in selected)),
                            "context": " ".join(
                                w["text"] for w in words[max(0, start - 8) : end + 4]
                            ),
                        }
                    )
    return matches


def verify_fields(data, schema, document):
    grounded, fields = deepcopy(data), {}
    for path, value, spec, in_array in fields_in(data, schema):
        evidence = source_matches(value, document)
        occurrences = []
        for ev in evidence:
            if not any(
                ev["page"] == other["page"] and overlap(ev["bbox"], other["bbox"]) > 0.5
                for other in occurrences
            ):
                occurrences.append(ev)
        label = (
            path.split("/")[-1] + " " + spec.get("description", "") + " " + spec.get("title", "")
        )
        labels = set(re.findall(r"[a-z]+", label.lower()))
        nearby = set(re.findall(r"[a-z]+", " ".join(e["context"] for e in evidence).lower()))
        ocr = [e["ocr_score"] for e in evidence if e["origin"] == "ocr"]
        features = {
            "source_count": min(len(occurrences), 10) / 10,
            "native_match": float(any(e["origin"] == "native" for e in evidence)),
            "ocr_match": float(bool(ocr)),
            "ocr_score": min(ocr, default=0),
            "ocr_score_available": float(bool(ocr)),
            "label_overlap": len(labels & nearby) / max(1, len(labels)),
            "numeric": float(kind(spec) in {"number", "integer"}),
            "in_array": float(in_array),
            "length": min(len(str(value)), 100) / 100,
            "shared_source": 0.0,
            "schema_valid": float(value is not None),
        }
        status = (
            "missing"
            if value is None
            else "source_matched"
            if len(occurrences) == 1
            else "ambiguous"
            if occurrences
            else "unsupported"
        )
        if status != "source_matched":
            set_value(grounded, path, None)
        fields[path] = {
            "value": value,
            "status": status,
            "evidence": evidence,
            "features": features,
            "probability": None,
            "confidence_status": "unavailable",
        }
    for path, field in fields.items():
        if field["status"] != "source_matched":
            continue
        first = field["evidence"][0]
        for other_path, other in fields.items():
            if other_path == path or not equal(field["value"], other["value"]):
                continue
            if any(
                e["page"] == first["page"] and overlap(e["bbox"], first["bbox"]) > 0.5
                for e in other["evidence"]
            ):
                field["features"]["shared_source"] = 1.0
                field["status"] = "ambiguous"
                set_value(grounded, path, None)
    return grounded, fields
