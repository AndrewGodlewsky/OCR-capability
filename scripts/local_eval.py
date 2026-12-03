"""Verify private shipment fixtures and score saved outputs from any spike offline."""

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    result = json.loads(Path(path).read_bytes(), object_pairs_hook=pairs)
    json.dumps(result, allow_nan=False)
    return result


def equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isfinite(a) and math.isfinite(b) and a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def pointer(path, key):
    return path + "/" + str(key).replace("~", "~0").replace("/", "~1")


def leaves(value, path=""):
    if isinstance(value, (dict, list)):
        items = value.items() if isinstance(value, dict) else enumerate(value)
        for key, item in items:
            yield from leaves(item, pointer(path, key))
    else:
        yield path, value


def arrays(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from arrays(item, pointer(path, key))
    elif isinstance(value, list):
        yield path, value


def grade(truth, candidate):
    expected, actual = dict(leaves(truth)), dict(leaves(candidate))
    required = {p: v for p, v in expected.items() if v is not None}
    returned = {p: v for p, v in actual.items() if v is not None}
    correct = sum(p in expected and equal(expected[p], v) for p, v in returned.items())
    exact = sum(p in actual and equal(v, actual[p]) for p, v in expected.items())
    numeric = {p: v for p, v in expected.items() if type(v) in (int, float)}
    actual_tables = dict(arrays(candidate))
    tables = {}
    for path, rows in arrays(truth):
        other = actual_tables.get(path, [])
        tables[path] = {
            "expected_rows": len(rows),
            "returned_rows": len(other),
            "correct_ordered_rows": sum(equal(a, b) for a, b in zip(rows, other)),
            "exact": path in actual_tables and equal(rows, other),
        }
    return {
        "reference_fields_including_null": len(expected),
        "exact_fields_including_null": exact,
        "exact_field_accuracy": exact / len(expected) if expected else None,
        "expected_nonnull": len(required),
        "returned_nonnull": len(returned),
        "correct_nonnull": correct,
        "wrong_or_extra_nonnull": len(returned) - correct,
        "precision": correct / len(returned) if returned else None,
        "nonnull_recovery": correct / len(required) if required else None,
        "expected_null": sum(v is None for v in expected.values()),
        "correct_null": sum(
            v is None and p in actual and actual[p] is None for p, v in expected.items()
        ),
        "nonnull_where_reference_null": sum(
            v is None and p in returned for p, v in expected.items()
        ),
        "missing_nonnull": sum(p not in actual or actual[p] is None for p in required),
        "missing_keys": sorted(expected.keys() - actual.keys()),
        "extra_keys": sorted(actual.keys() - expected.keys()),
        "numeric_fields": len(numeric),
        "numeric_correct": sum(p in actual and equal(v, actual[p]) for p, v in numeric.items()),
        "candidate_exact": equal(truth, candidate),
        "tables": tables,
        "historical_nonnull_denominator": len(expected),
    }


def verify_fixture(root, expected_digest):
    root = Path(root).resolve()
    if digest(root / "manifest.json") != expected_digest:
        raise ValueError("fixture manifest differs from the committed descriptor")
    manifest = read_json(root / "manifest.json")
    required = {manifest["truth"], manifest["schema"]}
    required.update(doc["pdf"] for doc in manifest["documents"])
    required.update(
        doc["adapted_schema"] for doc in manifest["documents"] if "adapted_schema" in doc
    )
    required.update(
        path for doc in manifest["documents"] for path in doc.get("adapted_schemas", [])
    )
    if not required.issubset(manifest["files"]):
        raise ValueError("fixture lacks required input hashes")
    for name, expected in manifest["files"].items():
        relative = PurePosixPath(name)
        path = (root / name).resolve()
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or "\\" in name
            or not path.is_relative_to(root)
        ):
            raise ValueError("fixture path must stay inside the fixture")
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"frozen fixture file missing or changed: {name}")
    truth = read_json(root / manifest["truth"])
    identifiers = [d["id"] for d in manifest["documents"]]
    if len(identifiers) != len(set(identifiers)) or set(truth) != set(identifiers):
        raise ValueError("document set differs from reference")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["verify", "score"])
    parser.add_argument(
        "--case",
        choices=sorted(p.stem for p in (ROOT / "bench/local").glob("*.json")),
        default="shipment-v1",
    )
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--source-checked", type=Path)
    parser.add_argument("--experiment")
    parser.add_argument(
        "--schema-profile",
        choices=["original", "field-confidence-adapted", "field-confidence-partitioned"],
    )
    parser.add_argument("--provenance", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    descriptor = read_json(ROOT / "bench/local" / (args.case + ".json"))
    args.fixture = args.fixture or ROOT / descriptor["fixture_path"]
    manifest = verify_fixture(args.fixture, descriptor["manifest_sha256"])
    if manifest["id"] != descriptor["id"] or descriptor["id"] != args.case:
        raise ValueError("descriptor and fixture identities differ")
    if args.command == "verify":
        print(
            f"Verified {manifest['id']}: {len(manifest['documents'])} documents; {len(manifest['files'])} frozen files"
        )
        return
    if not all((args.predictions, args.experiment, args.schema_profile, args.provenance, args.out)):
        parser.error(
            "score requires --predictions, --experiment, --schema-profile, --provenance and --out"
        )
    provenance = read_json(args.provenance)
    if not isinstance(provenance, dict) or not provenance:
        raise ValueError("nonempty run provenance object required")
    truth = read_json(args.fixture / manifest["truth"])
    views = {"proposals": args.predictions}
    if args.source_checked:
        views["source_checked"] = args.source_checked
    report = {
        "fixture": manifest["id"],
        "manifest_sha256": descriptor["manifest_sha256"],
        "scorer": "local-exact-v1",
        "scorer_sha256": digest(__file__),
        "experiment": args.experiment,
        "schema_profile": args.schema_profile,
        "provenance": provenance,
        "provenance_sha256": digest(args.provenance),
        "grades": {},
        "mismatches": [],
    }
    for name, path in views.items():
        candidate = read_json(path)
        if not isinstance(candidate, dict):
            raise ValueError(
                "predictions must be a combined document object; use {} for failed/missing cases"
            )
        report["grades"][name] = {
            "prediction_sha256": digest(path),
            "overall": grade(truth, candidate),
            "documents": {
                key: grade(value, candidate.get(key, {})) for key, value in truth.items()
            },
            "absent_document_results": sorted(truth.keys() - candidate.keys()),
        }
        expected, actual = dict(leaves(truth)), dict(leaves(candidate))
        for key in sorted(expected.keys() | actual.keys()):
            if key in expected and key in actual and equal(expected[key], actual[key]):
                continue
            report["mismatches"].append(
                {
                    "view": name,
                    "path": key,
                    "expected_present": key in expected,
                    "actual_present": key in actual,
                    "expected": expected.get(key),
                    "actual": actual.get(key),
                }
            )
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Scored {len(truth)} documents; report: {args.out / 'report.json'}")


if __name__ == "__main__":
    main()
