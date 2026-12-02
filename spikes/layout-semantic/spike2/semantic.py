"""First scalar-only semantic diagnostic; all results require review."""

import hashlib
import json

from jsonschema import Draft202012Validator, FormatChecker

from .schema import compile_schema, kind, pointer


def admit(schema):
    schema = compile_schema(schema)
    properties = schema["properties"]
    if len(properties) > 25 or any(kind(spec) != "string" for spec in properties.values()):
        raise ValueError("initial semantic diagnostic supports at most 25 top-level string fields")
    return schema


def prompt_for(schema, text):
    schema = admit(schema)
    template = {key: "verbatim-string" for key in schema["properties"]}
    descriptions = "\n".join(
        key
        + ": "
        + "; ".join(str(spec[k]) for k in ("title", "description", "x-labels") if k in spec)
        for key, spec in schema["properties"].items()
    )
    return (
        "<|im_start|>system\nYou are NuExtract, an information extraction tool created by NuMind."
        "<|im_end|>\n<|im_start|>user\n# Template:\n"
        + json.dumps(template, ensure_ascii=False)
        + "\n# Field meanings (not source facts):\n"
        + descriptions
        + "\n# Context:\n"
        + text
        + "<|im_end|>\n<|im_start|>assistant\n"
    )


def interpret(response, schema, text):
    schema = admit(schema)
    data = {key: None for key in schema["properties"]}
    issues = ["semantic_role_unverified", "document_coverage_unverified"]
    fields = {
        pointer("", key): {
            "probability_correct": None,
            "score": None,
            "evidence": None,
            "alternatives": [],
        }
        for key in data
    }

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate model key")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError("nonfinite JSON constant")

    try:
        proposals = json.loads(
            response.get("content", ""),
            object_pairs_hook=unique_object,
            parse_constant=invalid_constant,
        )
    except (ValueError, TypeError):
        proposals = None
    valid = isinstance(proposals, dict) and not (set(proposals) - set(data))
    finished = response.get("stop_type") == "eos" and response.get("truncated") is False
    if not valid:
        issues.append("malformed_or_extra_model_output")
    if not finished:
        issues.append("generation_incomplete")
    if isinstance(proposals, dict):
        for key, spec in schema["properties"].items():
            value = proposals.get(key)
            field = fields[pointer("", key)]
            if value is not None and value != "":
                field["alternatives"].append(value)
            if not (
                valid
                and finished
                and isinstance(value, str)
                and value
                and Draft202012Validator(spec, format_checker=FormatChecker()).is_valid(value)
            ):
                continue
            # Exact matching is deliberately conservative; role correctness is still unverified.
            positions = [index for index in range(len(text)) if text.startswith(value, index)]
            if len(positions) != 1:
                continue
            start = positions[0]
            data[key] = value
            field["evidence"] = {"start": start, "end": start + len(value), "text": value}
    shared = {}
    for key in data:
        evidence = fields[pointer("", key)]["evidence"]
        if evidence:
            shared.setdefault((evidence["start"], evidence["end"]), []).append(key)
    for keys in shared.values():
        if len(keys) > 1:
            issues.append("shared_source_span")
            for key in keys:
                data[key] = None
                fields[pointer("", key)]["evidence"] = None
    return {
        "version": 1,
        "payload": None,
        "data": data,
        "fields": fields,
        "complete": False,
        "status": "review_required",
        "issues": issues,
        "raw_response": response,
        "canonical_text_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "schema_valid": Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(data),
    }
