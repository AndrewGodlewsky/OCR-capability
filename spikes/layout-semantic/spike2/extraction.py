"""Bounded full-schema candidates. Evidence is necessary, never proof of business correctness."""

import copy
import hashlib
import json

from jsonschema import Draft202012Validator, FormatChecker

from .mapping import assign, lookup, prepare, row_prompt, scalar_prompt
from .projection import resolve, strict_json
from .tables import field_sources, physical_rows


def extract(schema, document, generate, token_count):
    plan = prepare(schema)
    rows, row_issues = physical_rows(document)
    result = {
        "version": "docling-nuextract-full-v1",
        "data": copy.deepcopy(plan["empty"]),
        "proposal_data": copy.deepcopy(plan["empty"]),
        "payload": None,
        "complete": False,
        "status": "review_required",
        "fields": {},
        "row_sources": {},
        "row_coverage": {},
        "calls": [],
        "proposal_rejections": {"unknown_rows": 0, "duplicate_rows": 0, "malformed_rows": 0},
        "pages": [{"page": p["id"], "status": "unprocessed"} for p in document["pages"]],
        "issues": list(document.get("issues", []))
        + row_issues
        + ["coverage_not_certified", "business_roles_not_verified", "confidence_not_calibrated"],
        "source_sha256": document.get("source_sha256"),
    }
    sources = document["elements"]
    proposals = {field["path"]: [] for field in plan["scalars"]}

    def call(prompt, label):
        if len(result["calls"]) >= 16:
            result["issues"].append("call_budget_exceeded")
            return None
        response = generate(prompt)
        record = {
            "purpose": label,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "input_tokens": token_count(prompt),
            "response": response,
        }
        result["calls"].append(record)
        if response.get("stop_type") != "eos" or response.get("truncated", True):
            result["issues"].append("output_incomplete")
            return None
        try:
            decoded = strict_json(response["content"])
            if not isinstance(decoded, dict):
                raise ValueError("expected object")
            return decoded
        except (ValueError, TypeError, KeyError):
            result["issues"].append("invalid_model_json")
            return None

    def bounded(fields, items, build):
        """Split only whole source elements/rows and field groups; never truncate context."""
        prompt = build(fields, items)
        if token_count(prompt) <= 6144:
            yield fields, items, prompt
        elif len(items) > 1:
            mid = len(items) // 2
            yield from bounded(fields, items[:mid], build)
            yield from bounded(fields, items[mid:], build)
        elif len(fields) > 1:
            mid = len(fields) // 2
            yield from bounded(fields[:mid], items, build)
            yield from bounded(fields[mid:], items, build)
        else:
            result["issues"].append("indivisible_input_over_budget")

    for page in result["pages"]:
        selected = [s for s in sources if s["page"] == page["page"]]
        if not selected:
            page["status"] = "no_source_elements"
            continue
        compact = [{k: s[k] for k in ("id", "text", "bbox") if k in s} for s in selected]
        before = len(result["calls"])
        for start in range(0, len(plan["scalars"]), 25):
            for fields, items, prompt in bounded(
                plan["scalars"][start : start + 25], compact, scalar_prompt
            ):
                decoded = call(
                    prompt,
                    {"kind": "scalars", "page": page["page"], "paths": [f["path"] for f in fields]},
                )
                if decoded is not None:
                    ids = {s["id"] for s in items}
                    for field in fields:
                        proposals[field["path"]].append(
                            resolve(
                                lookup(decoded, field["path"]),
                                field["spec"],
                                [s for s in selected if s["id"] in ids],
                            )
                        )
        page["status"] = "attempted_unverified" if len(result["calls"]) > before else "unprocessed"

    for field in plan["scalars"]:
        alternatives = proposals[field["path"]]
        valid = [a for a in alternatives if a["value"] is not None]
        distinct = {json.dumps(a["value"], sort_keys=True, allow_nan=False) for a in valid}
        resolved = (
            copy.deepcopy(valid[0]) if len(distinct) == 1 else resolve(None, field["spec"], [])
        )
        resolved["alternatives"] = alternatives
        if len(distinct) > 1:
            resolved["status"] = "conflict"
            result["issues"].append("conflicting_values")
        result["fields"][field["path"]] = resolved
        assign(result["data"], field["path"], resolved["value"])
        raw_values = {
            json.dumps(a["proposed_value"], allow_nan=False): a["proposed_value"]
            for a in alternatives
            if a.get("proposed_value") is not None
        }
        assign(
            result["proposal_data"],
            field["path"],
            next(iter(raw_values.values())) if len(raw_values) == 1 else None,
        )

    for array in plan["arrays"]:
        accepted, returned, duplicate = {}, set(), set()
        # Output budgeting is conservative; actual stop metadata still gates every response.
        group_size = max(1, min(20, 1400 // (25 * len(array["fields"]) + 20)))
        for start in range(0, len(rows), group_size):
            batch = rows[start : start + group_size]

            def build(fields, items):
                return row_prompt({**array, "fields": fields}, items, [])

            for fields, items, prompt in bounded(array["fields"], batch, build):
                before = len(result["calls"])
                decoded = call(
                    prompt,
                    {"kind": "rows", "path": array["path"], "row_ids": [r["id"] for r in items]},
                )
                if len(result["calls"]) > before:
                    for page in result["pages"]:
                        if page["page"] in {r["page"] for r in items}:
                            page["status"] = "attempted_unverified"
                if decoded is None:
                    continue
                emitted = decoded.get("rows")
                if isinstance(emitted, dict):
                    emitted = [
                        {"source_row_id": key, "values": value}
                        for key, value in emitted.items()
                        if value is not None
                    ]
                if not isinstance(emitted, list):
                    result["issues"].append("invalid_row_response")
                    continue
                indexed = {row["id"]: row for row in items}
                seen = set()
                for candidate in emitted:
                    if not isinstance(candidate, dict) or not isinstance(
                        candidate.get("source_row_id"), str
                    ):
                        result["issues"].append("invalid_row_response")
                        result["proposal_rejections"]["malformed_rows"] += 1
                        continue
                    identity = candidate["source_row_id"]
                    if identity not in indexed:
                        result["issues"].append("unknown_row_id")
                        result["proposal_rejections"]["unknown_rows"] += 1
                        continue
                    if identity in seen:
                        duplicate.add(identity)
                        result["proposal_rejections"]["duplicate_rows"] += 1
                        result["issues"].append("duplicate_row_id")
                        continue
                    seen.add(identity)
                    returned.add(identity)
                    row = indexed[identity]
                    ids = {c["id"] for c in row["cells"]}
                    row_sources = [s for s in sources if s["id"] in ids]
                    entry = accepted.setdefault(identity, {})
                    for field in fields:
                        entry[field["path"]] = resolve(
                            lookup(candidate.get("values"), field["path"]),
                            field["spec"],
                            field_sources(field, row, row_sources),
                        )
        output, identities = [], []
        for row in rows:
            entry = accepted.get(row["id"], {})
            if row["id"] in duplicate or not any(f["value"] is not None for f in entry.values()):
                continue
            item = {}
            index = len(output)
            for field in array["fields"]:
                value = entry.get(field["path"], resolve(None, field["spec"], []))
                assign(item, field["path"], value["value"])
                result["fields"][f"{array['path']}/{index}{field['path']}"] = value
            output.append(item)
            identities.append(row["id"])
        assign(result["data"], array["path"], output or None)
        raw_output = []
        for row in rows:
            entry = accepted.get(row["id"], {})
            if row["id"] in duplicate or not any(
                f.get("proposed_value") is not None for f in entry.values()
            ):
                continue
            item = {}
            for field in array["fields"]:
                assign(item, field["path"], entry.get(field["path"], {}).get("proposed_value"))
            raw_output.append(item)
        assign(result["proposal_data"], array["path"], raw_output or None)
        result["row_sources"][array["path"]] = identities
        result["row_coverage"][array["path"]] = {
            "complete": None,
            "proposed": len(rows),
            "returned": len(returned),
            "unreturned": [r["id"] for r in rows if r["id"] not in returned],
            "unprojected": [r["id"] for r in rows if r["id"] not in identities],
        }
        result["issues"].append("row_completeness_unknown" if rows else "table_not_detected")
    owners = {}
    for path, field in result["fields"].items():
        if field["value"] is not None:
            ev = field["evidence"]
            owners.setdefault((ev["page"], ev["start"], ev["end"]), []).append(path)
    groups = []
    for (page, start, end), paths in sorted(owners.items()):
        if groups and groups[-1][0] == page and start < groups[-1][1]:
            groups[-1][1] = max(end, groups[-1][1])
            groups[-1][2].extend(paths)
        else:
            groups.append([page, end, list(paths)])
    for _, _, paths in groups:
        if len(paths) > 1:
            result["issues"].append("shared_source_roles")
            for path in paths:
                result["fields"][path].update(value=None, status="shared_source_roles")
                assign(result["data"], path, None)
    result["issues"] = sorted(set(result["issues"]))
    result["schema_violations"] = [
        {"path": list(error.path), "keyword": error.validator}
        for error in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(
            result["data"]
        )
    ]
    return result
