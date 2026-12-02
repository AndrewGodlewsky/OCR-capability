"""Run trusted repository manifests without sharing spike dependency environments."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_COMMANDS = (
    "sync",
    "lint",
    "format",
    "test",
    "build",
    "test-offline",
    "evaluate",
    "build-audit",
    "privacy",
)


def load_spikes(root=ROOT):
    records = {}
    for path in sorted((root / "spikes").glob("*/spike.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise ValueError(f"{path}: expected an object")
        name = record.get("id", "")
        status = record.get("status")
        commands = record.get("commands")
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[a-z][a-z0-9-]*", name)
            or name != path.parent.name
            or name in records
            or status not in ("implemented", "planned")
            or not isinstance(record.get("description"), str)
            or not isinstance(commands, dict)
        ):
            raise ValueError(f"{path}: invalid id, status, description or commands")
        if not (path.parent / "README.md").is_file():
            raise ValueError(f"{name}: missing README.md")
        if status == "planned" and commands:
            raise ValueError(f"{name}: planned spikes cannot advertise runnable commands")
        if status == "implemented":
            for filename in ("pyproject.toml", "uv.lock", "Dockerfile"):
                if not (path.parent / filename).is_file():
                    raise ValueError(f"{name}: missing {filename}")
            if not set(REQUIRED_COMMANDS) <= commands.keys():
                raise ValueError(f"{name}: missing required build/test/audit commands")
        for action, argv in commands.items():
            if (
                not re.fullmatch(r"[a-z][a-z0-9-]*", action)
                or not isinstance(argv, list)
                or not argv
                or any(not isinstance(arg, str) or not arg for arg in argv)
            ):
                raise ValueError(f"{name}/{action}: expected a nonempty argument array")
        records[name] = record
    if not records:
        raise ValueError("No spike manifests found")
    return records


def matrix(records):
    return {"include": [{"id": key} for key, r in records.items() if r["status"] == "implemented"]}


def run(record, action, root=ROOT):
    if record["status"] != "implemented":
        raise ValueError(f"{record['id']} is planned, not implemented")
    if action not in record["commands"]:
        raise ValueError(f"Unknown command {action!r} for {record['id']}")
    return subprocess.run(record["commands"][action], cwd=root, shell=False).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("list", "matrix", "check"):
        sub.add_parser(action)
    execute = sub.add_parser("run")
    execute.add_argument("spike")
    execute.add_argument("command")
    args = parser.parse_args()
    try:
        records = load_spikes()
        if args.action == "matrix":
            print(json.dumps(matrix(records)))
        elif args.action == "list":
            for name, record in records.items():
                print(f"{name}: {record['status']} - {record['description']}")
        elif args.action == "check":
            print(f"Validated {len(records)} spike manifests")
        else:
            if args.spike not in records:
                raise ValueError(f"Unknown spike: {args.spike}")
            return run(records[args.spike], args.command)
    except (ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
