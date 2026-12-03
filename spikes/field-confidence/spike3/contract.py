"""Strict JSON and loss-aware conversion of the existing bounded schema contract."""

import json

from .schema import compile_schema, kind, pointer


def loads(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def constant(value):
        raise ValueError(f"nonfinite JSON constant: {value}")

    result = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    # Decimal exponent overflow (1e999) does not call parse_constant.
    json.dumps(result, allow_nan=False)
    return result


def prepare(schema):
    admitted = compile_schema(schema)
    descriptions = []

    def visit(node, path=""):
        label = "; ".join(str(node[k]) for k in ("title", "description", "x-labels") if k in node)
        if label:
            descriptions.append(f"{path or '/'}: {label}")
        typ = kind(node)
        if typ == "object":
            return {
                key: visit(value, pointer(path, key)) for key, value in node["properties"].items()
            }
        if typ == "array":
            return [visit(node["items"], path + "/*")]
        if typ == "string":
            values = node.get("enum", [])
            if len(values) > 1 and all(isinstance(v, str) for v in values):
                return values
            return node.get("format", "verbatim-string")
        return typ

    template = visit(admitted)
    instructions = "\n".join(descriptions)
    if "<|" in instructions + json.dumps(template):
        raise ValueError("reserved model delimiter in schema")
    return {"schema": admitted, "template": template, "instructions": instructions}
