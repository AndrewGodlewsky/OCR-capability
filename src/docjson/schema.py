"""A deliberately small, documented JSON Schema contract; never resolves references."""

import json
from copy import deepcopy

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError as JSONSchemaError

MAX_SCHEMA_BYTES = 128 * 1024


class SchemaError(ValueError):
    pass


def kind(spec):
    t = spec.get("type")
    if isinstance(t, list):
        non_null = [v for v in t if v != "null"]
        if len(t) != 2 or len(non_null) != 1 or "null" not in t:
            raise SchemaError("Only a single type plus null is supported")
        return non_null[0]
    return t


def pointer(base, key):
    return base + "/" + str(key).replace("~", "~0").replace("/", "~1")


def compile_schema(schema):
    if not isinstance(schema, dict):
        raise SchemaError("Schema must be an object")
    try:
        encoded = json.dumps(schema, allow_nan=False)
    except (ValueError, TypeError) as exc:
        raise SchemaError("Schema must contain finite JSON values") from exc
    if len(encoded.encode()) > MAX_SCHEMA_BYTES:
        raise SchemaError("Schema exceeds 128 KiB")
    common = {"type", "title", "description", "default", "examples", "$comment", "x-labels"}
    allowed = {
        "object": {"properties", "required", "additionalProperties"},
        "array": {"items", "minItems", "maxItems"},
        "string": {"enum", "const", "minLength", "maxLength", "format"},
        "number": {"enum", "const", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"},
        "integer": {"enum", "const", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"},
        "boolean": {"enum", "const"},
    }
    leaves = 0

    def visit(node, path="", depth=1, in_array=False):
        nonlocal leaves
        if not isinstance(node, dict) or depth > 5:
            raise SchemaError(f"{path or '/'}: schema must be an object with depth <= 5")
        t = kind(node)
        if t not in allowed:
            raise SchemaError(f"{path or '/'}: explicit supported type required")
        keys = common | allowed[t] | ({"$schema"} if not path else set())
        unknown = set(node) - keys
        if unknown:
            raise SchemaError(f"{path or '/'}: unsupported keywords {sorted(unknown)}")
        if "$schema" in node and node["$schema"] != "https://json-schema.org/draft/2020-12/schema":
            raise SchemaError("Only JSON Schema Draft 2020-12 is supported")
        if "x-labels" in node and (
            not isinstance(node["x-labels"], list)
            or not node["x-labels"]
            or len(node["x-labels"]) > 20
            or any(
                not isinstance(v, str) or not v.strip() or len(v) > 120 for v in node["x-labels"]
            )
        ):
            raise SchemaError(f"{path}: x-labels must be 1-20 nonempty strings of <=120 characters")
        if t == "object":
            if (
                in_array
                and depth > 1
                and any(kind(v) in {"array", "object"} for v in node.get("properties", {}).values())
            ):
                raise SchemaError(f"{path}: array items must be flat objects")
            if node.get("additionalProperties") is not False:
                raise SchemaError(f"{path or '/'}: additionalProperties must be false")
            props = node.get("properties")
            if not isinstance(props, dict) or not props or len(props) > 100:
                raise SchemaError(f"{path or '/'}: 1-100 properties required")
            for key, val in props.items():
                if not key or len(key) > 120:
                    raise SchemaError(f"{path}: property names must contain 1-120 characters")
                visit(val, pointer(path, key), depth + 1, in_array)
        elif t == "array":
            if (
                in_array
                or not isinstance(node.get("maxItems"), int)
                or not 1 <= node["maxItems"] <= 1000
            ):
                raise SchemaError(
                    f"{path}: arrays require maxItems between 1 and 1000 and cannot nest"
                )
            if not isinstance(node.get("items"), dict) or kind(node["items"]) != "object":
                raise SchemaError(f"{path}: array items must be objects")
            visit(node["items"], path + "/*", depth + 1, True)
        else:
            leaves += 1
            if leaves > 100:
                raise SchemaError("Schema exceeds 100 leaf fields")
            if node.get("format") not in (None, "date", "date-time"):
                raise SchemaError(f"{path}: only date and date-time formats are supported")

    if schema.get("type") != "object":
        raise SchemaError("Root type must be object")
    try:
        # Check bounded shape first: do not recurse through unbounded schemas in the validator.
        visit(schema)
        Draft202012Validator.check_schema(schema)
    except (JSONSchemaError, RecursionError, TypeError, AttributeError) as exc:
        raise SchemaError("Invalid or excessively nested schema") from exc
    return deepcopy(schema)
