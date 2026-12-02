"""Caller-shaped candidates with honest score provenance; never an approval decision."""

import hashlib
import json
import math
import time
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from .extraction import normalize
from .pipeline import run_pipeline
from .recognition import MAX_PDF_BYTES, DocumentError
from .schema import MAX_SCHEMA_BYTES, SchemaError, compile_schema, kind, pointer


def request_schema(schema=None, template=None):
    if (schema is None) == (template is None):
        raise SchemaError("Supply exactly one schema or template")
    if schema is not None:
        return compile_schema(schema)
    try:
        if len(json.dumps(template, allow_nan=False).encode()) > MAX_SCHEMA_BYTES:
            raise SchemaError("Template exceeds 128 KiB")
    except (ValueError, TypeError, RecursionError) as exc:
        raise SchemaError("Template must contain bounded, finite JSON values") from exc

    def infer(value, depth=1):
        if depth > 5:
            raise SchemaError("Template depth exceeds 5")
        if isinstance(value, dict):
            return {
                "type": "object",
                "additionalProperties": False,
                "properties": {key: infer(v, depth + 1) for key, v in value.items()},
                "required": list(value),
            }
        if isinstance(value, list):
            if len(value) != 1 or not isinstance(value[0], dict):
                raise SchemaError("Template arrays require exactly one object prototype")
            return {"type": "array", "maxItems": 1000, "items": infer(value[0], depth + 1)}
        if value is None:
            return {"type": ["string", "null"]}
        types = {str: "string", bool: "boolean", int: "integer", float: "number"}
        if type(value) not in types:
            raise SchemaError("Unsupported template value")
        return {"type": types[type(value)]}

    return compile_schema(infer(template))


def confidence(score=None):
    return {
        "score": score,
        "kind": "model_score" if score is not None else "unavailable",
        "calibrated": False,
        "probability_correct": None,
    }


def grounded(evidence, pages):
    if not isinstance(evidence, dict):
        return False
    page, start, end = (evidence.get(k) for k in ("page", "start", "end"))
    if type(page) is not int or not 1 <= page <= len(pages):
        return False
    text = pages[page - 1]["text"]
    return (
        type(start) is int
        and type(end) is int
        and 0 <= start < end <= len(text)
        and text[start:end] == evidence.get("text")
    )


def assemble(baseline, schema, suggestions=None):
    schema = compile_schema(schema)
    pages = baseline["pages"]
    fields, containers = {}, {}
    model = suggestions or {}
    by_path = {}
    for value in model.get("suggestions", []):
        by_path.setdefault(value["path"], []).append(value)

    def scalar(spec, path, existing, present):
        options, discarded = [], 0
        validator = Draft202012Validator(spec, format_checker=FormatChecker())
        for item in by_path.get(path, []):
            score = item.get("model_score")
            if (
                not grounded(item, pages)
                or type(score) not in (int, float)
                or not math.isfinite(score)
                or not 0 <= score <= 1
            ):
                discarded += 1
                continue
            try:
                value = normalize(item["text"], spec)
            except ValueError:
                discarded += 1
                continue
            if not validator.is_valid(value):
                discarded += 1
                continue
            evidence = {k: item[k] for k in ("page", "start", "end", "text")}
            evidence.update(engine=pages[item["page"] - 1]["engine"], method="gliner2")
            options.append(
                {
                    "value": value,
                    "method": "gliner2",
                    "confidence": confidence(score),
                    "evidence": evidence,
                    "signals": {"ocr_score": None},
                }
            )
        labels = [(existing, baseline.get("evidence", {}).get(path), True)] if present else []
        labels += [
            (None, item["evidence"], False)
            for item in baseline.get("field_candidates", [])
            if item["path"] == path
        ]
        for value, evidence, verify_existing in labels:
            valid = grounded(evidence, pages)
            if valid:
                try:
                    recovered = normalize(evidence["text"], spec)
                    valid = (
                        not verify_existing
                        or (type(recovered) is type(value) and recovered == value)
                    ) and validator.is_valid(recovered)
                    value = recovered
                except ValueError:
                    valid = False
            if valid:
                options.append(
                    {
                        "value": value,
                        "method": "baseline",
                        "confidence": confidence(),
                        "evidence": evidence,
                        "signals": {"ocr_score": evidence.get("ocr_score")},
                    }
                )
            else:
                discarded += 1
        # Only model scores are comparable. A valid unscored baseline is a fallback, not score 1.
        options.sort(
            key=lambda o: (
                -(o["confidence"]["score"] if o["confidence"]["score"] is not None else -1),
                o["evidence"]["page"],
                o["evidence"]["start"],
                o["evidence"]["end"],
            )
        )
        unique, seen = [], set()
        for option in options:
            key = json.dumps(option["value"], sort_keys=True, allow_nan=False)
            if key not in seen:
                seen.add(key)
                unique.append(option)
        selected = (
            unique[0]
            if unique
            else {
                "value": None,
                "method": None,
                "confidence": confidence(),
                "evidence": None,
                "signals": {"ocr_score": None},
            }
        )
        reasons = ["multiple_values"] if len(unique) > 1 else []
        if any(
            i["path"] == path and i["code"] in {"ambiguous", "reused_evidence"}
            for i in baseline["issues"]
        ):
            reasons.append("baseline_conflict")
        fields[path] = {
            **selected,
            "status": ("ambiguous" if reasons else "found") if unique else "missing",
            "ambiguity_reasons": reasons,
            "related_fields": [],
            "alternatives": unique[1:5],
            "alternative_count": max(0, len(unique) - 1),
            "alternatives_truncated": len(unique) > 5,
            "discarded_candidates": discarded,
        }
        return selected["value"]

    def visit(spec, existing, path="", present=True):
        t = kind(spec)
        if t == "object":
            containers[path] = {
                "type": "object",
                "status": "unverified_structure",
                "confidence": confidence(),
            }
            current = existing if isinstance(existing, dict) else {}
            return {
                key: visit(child, current.get(key), pointer(path, key), key in current)
                for key, child in spec["properties"].items()
            }
        if t == "array":
            rows = existing if isinstance(existing, list) else []
            containers[path] = {
                "type": "array",
                "status": "unverified_structure" if rows else "missing",
                "confidence": confidence(),
                "observed_rows": len(rows),
                "completeness": "unknown",
                "item_schema": spec["items"],
            }
            return (
                [visit(spec["items"], row, pointer(path, i)) for i, row in enumerate(rows)]
                if rows
                else None
            )
        return scalar(spec, path, existing, present)

    data = visit(schema, baseline.get("candidate", {}))
    owners = {}
    for path, field in fields.items():
        if field["evidence"]:
            key = tuple(field["evidence"][k] for k in ("page", "start", "end"))
            owners.setdefault(key, []).append(path)
    for paths in owners.values():
        if len(paths) > 1:
            for path in paths:
                fields[path]["status"] = "ambiguous"
                fields[path]["ambiguity_reasons"].append("shared_source_span")
                fields[path]["related_fields"] = sorted(p for p in paths if p != path)
    errors = [
        {"path": "".join(pointer("", p) for p in err.absolute_path), "message": err.message}
        for err in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(data)
    ]
    return {
        "status": "best_effort",
        "payload": None,
        "data": data,
        "fields": fields,
        "containers": containers,
        "validation": {"valid": not errors, "issues": errors},
        "baseline_status": baseline["status"],
        "issues": list(baseline["issues"]),
        "pages": pages,
        "metadata": {
            **baseline["metadata"],
            "response_version": "best-effort-v1",
            "selection_policy": "highest_valid_model_score_then_unscored_baseline",
            "confidence_is_probability": False,
        },
        "model": {k: v for k, v in model.items() if k != "suggestions"},
    }


def run_best_effort(document: Path, schema, model_dir=None):
    schema = compile_schema(schema)
    start = time.perf_counter()
    if document.stat().st_size > MAX_PDF_BYTES:
        raise DocumentError("Document exceeds 25 MiB")
    with document.open("rb") as stream:
        input_kind = "pdf" if stream.read(1024).lstrip().startswith(b"%PDF-") else "image"
    baseline = run_pipeline(
        document, schema, input_image=input_kind == "image", collect_candidates=True
    )
    model = {"status": "disabled", "suggestions": []}
    if model_dir is not None:
        try:
            from .gliner import suggest

            model = suggest(baseline["pages"], schema, model_dir, prefer_highest_score=True)
        except Exception as exc:
            model = {"status": "unavailable", "suggestions": [], "error_type": type(exc).__name__}
            baseline["issues"].append(
                {
                    "path": "",
                    "code": "model_unavailable",
                    "message": "Local model failed or exceeded its limits; only baseline candidates are available",
                }
            )
    result = assemble(baseline, schema, model)
    result["metadata"].update(
        input_kind=input_kind,
        input_sha256=hashlib.sha256(document.read_bytes()).hexdigest(),
        seconds=round(time.perf_counter() - start, 3),
    )
    return result
