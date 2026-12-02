import argparse
import json
import sys
from pathlib import Path

from .recognition import DocumentError
from .schema import MAX_SCHEMA_BYTES, SchemaError, compile_schema
from .worker import WorkerError, run_isolated


def main():
    parser = argparse.ArgumentParser(description="Local PDF + JSON Schema extraction spike")
    commands = parser.add_subparsers(dest="command", required=True)
    extraction = commands.add_parser("extract")
    extraction.add_argument("--pdf", type=Path, required=True)
    extraction.add_argument("--schema", type=Path, required=True)
    extraction.add_argument("--out", type=Path)
    extraction.add_argument("--payload-out", type=Path, help="Write only a fully accepted payload")
    best = commands.add_parser(
        "best-effort", help="Caller-shaped review data with per-field scores"
    )
    best.add_argument("--document", type=Path, required=True, help="PDF or single PNG/JPEG")
    contract = best.add_mutually_exclusive_group(required=True)
    contract.add_argument("--schema", type=Path)
    contract.add_argument("--template", type=Path)
    best.add_argument("--model-dir", type=Path, help="Enable optional local GLiNER2")
    best.add_argument("--out", type=Path, required=True)
    suggestion = commands.add_parser("suggest", help="Experimental local GLiNER2 scalar candidates")
    suggestion.add_argument(
        "--result", type=Path, required=True, help="Existing extraction result JSON"
    )
    suggestion.add_argument("--schema", type=Path, required=True)
    suggestion.add_argument("--model-dir", type=Path, default=Path("models/gliner2-base-v1"))
    suggestion.add_argument("--out", type=Path, required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.command == "serve":
        import uvicorn

        uvicorn.run("docjson.api:app", host=args.host, port=args.port, access_log=False)
        return
    try:
        if args.command == "best-effort":
            from .best_effort import request_schema

            path = args.schema or args.template
            if path.stat().st_size > MAX_SCHEMA_BYTES:
                raise SchemaError("Schema/template exceeds 128 KiB")
            value = json.loads(path.read_text(encoding="utf-8-sig"))
            schema = request_schema(**{"schema" if args.schema else "template": value})
            result = run_isolated(args.document, schema, best_effort=True, model_dir=args.model_dir)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(
                json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
            )
            return  # Command success means a completed candidate response, never approval.
        if args.schema.stat().st_size > MAX_SCHEMA_BYTES:
            raise SchemaError("Schema exceeds 128 KiB")
        schema = compile_schema(json.loads(args.schema.read_text(encoding="utf-8")))
        if args.command == "suggest":
            from .gliner import suggest

            prior = json.loads(args.result.read_text(encoding="utf-8"))
            result = suggest(prior["pages"], schema, args.model_dir)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            return
        result = run_isolated(args.pdf, schema)
        output = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(output, encoding="utf-8")
        else:
            print(output)
        if args.payload_out and result["status"] == "accepted":
            args.payload_out.parent.mkdir(parents=True, exist_ok=True)
            args.payload_out.write_text(
                json.dumps(result["payload"], indent=2) + "\n", encoding="utf-8"
            )
        sys.exit(0 if result["status"] == "accepted" else 2)
    except (OSError, ValueError, SchemaError, DocumentError, WorkerError, RecursionError) as exc:
        print(f"Extraction failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
