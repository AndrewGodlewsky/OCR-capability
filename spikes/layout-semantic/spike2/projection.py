"""Resolve generated quotations against bounded actual source elements."""

import json
import math
import re
from decimal import Decimal

from jsonschema import Draft202012Validator, FormatChecker

from .schema import kind


def normalize(raw, spec):
    text = " ".join(str(raw).split())
    if kind(spec) in {"number", "integer"}:
        if not re.fullmatch(r"-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", text):
            raise ValueError("ambiguous number")
        decimal = Decimal(text.replace(",", ""))
        if len(decimal.as_tuple().digits) > 15:
            raise ValueError("numeric precision exceeds 15 significant digits")
        if kind(spec) == "integer":
            if decimal != decimal.to_integral_value():
                raise ValueError("not an integer")
            value = int(decimal)
        else:
            value = float(decimal)
            if not math.isfinite(value) or Decimal(str(value)) != decimal:
                raise ValueError("lossy number")
    elif kind(spec) == "boolean":
        if text.lower() not in {"true", "false", "yes", "no"}:
            raise ValueError("no explicit boolean")
        value = text.lower() in {"true", "yes"}
    else:
        value = text
    if not Draft202012Validator(spec, format_checker=FormatChecker()).is_valid(value):
        raise ValueError("original schema assertion failed")
    return value


def resolve(proposal, spec, sources):
    result = {
        "value": None,
        "evidence": None,
        "probability_correct": None,
        "score": None,
        "alternatives": [proposal] if proposal is not None else [],
        "status": "missing",
    }
    if proposal is None:
        return result
    if not isinstance(proposal, dict) or set(proposal) - {"value", "source_id"}:
        result["status"] = "malformed"
        return result
    raw = proposal.get("value")
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return result
    if not isinstance(raw, (str, int, float, bool)):
        result["status"] = "malformed"
        return result
    try:
        value = normalize(str(raw), spec)
    except ValueError:
        result["status"] = "invalid_value"
        return result
    result["proposed_value"] = value
    source_id = proposal.get("source_id")
    candidates = [item for item in sources if item["id"] == source_id] if source_id else sources
    matches = []
    for item in candidates:
        if kind(spec) in {"number", "integer"}:
            spans = re.finditer(r"(?<![\w.+-])-?\d[\d,]*(?:\.\d+)?(?![\w.-])", item["text"])
        elif kind(spec) == "boolean":
            spans = re.finditer(r"\b(?:true|false|yes|no)\b", item["text"], re.I)
        else:
            pattern = r"\s+".join(re.escape(word) for word in str(raw).strip().split())
            if str(raw).strip()[0].isalnum():
                pattern = r"(?<!\w)" + pattern
            if str(raw).strip()[-1].isalnum():
                pattern += r"(?!\w)"
            spans = re.finditer(pattern, item["text"])
        for match in spans:
            try:
                if normalize(match.group(), spec) != value:
                    continue
            except ValueError:
                continue
            matches.append(
                {
                    "page": item["page"],
                    "start": item["start"] + match.start(),
                    "end": item["start"] + match.end(),
                    "text": match.group(),
                    "source_id": item["id"],
                    "bbox": item.get("bbox"),
                    "origin": item.get("origin", "unknown"),
                }
            )
    if len(matches) == 1:
        result.update(value=value, evidence=matches[0], status="grounded_unverified_role")
    else:
        result["status"] = "ambiguous" if matches else "ungrounded"
    return result


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("nonfinite JSON constant")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)
