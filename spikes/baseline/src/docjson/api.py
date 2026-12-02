"""Loopback demo API; set a bearer token before making it available to other users."""

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from .best_effort import request_schema
from .privacy import LocalBoundary, is_authorized
from .recognition import MAX_PDF_BYTES, DocumentError
from .schema import MAX_SCHEMA_BYTES, SchemaError, compile_schema
from .worker import WorkerError, run_isolated

app = FastAPI(title="Document extraction spike", version="0.1.0", docs_url=None, redoc_url=None)
slots = threading.BoundedSemaphore(2)
MAX_BODY_BYTES = MAX_PDF_BYTES + MAX_SCHEMA_BYTES + 1024 * 1024
EXAMPLES = Path(
    os.environ.get("DOCJSON_EXAMPLES")
    or next(
        (
            p / "examples"
            for p in Path(__file__).resolve().parents
            if (p / "examples/manifest.json").is_file()
        ),
        Path(__file__).resolve().parents[2] / "examples",
    )
)
KINDS = {"invoice", "packing-list", "shipping-document"}


class BodyTooLarge(Exception):
    pass


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        try:
            if int(headers.get(b"content-length", b"0")) > MAX_BODY_BYTES:
                raise BodyTooLarge
        except (ValueError, BodyTooLarge):
            return await JSONResponse({"detail": "Request body exceeds limit"}, status_code=413)(
                scope, receive, send
            )
        count = 0

        async def limited_receive():
            nonlocal count
            message = await receive()
            count += len(message.get("body", b""))
            if count > MAX_BODY_BYTES:
                raise HTTPException(413, "Request body exceeds limit")
            return message

        try:
            await self.app(scope, limited_receive, send)
        except BodyTooLarge:
            await JSONResponse({"detail": "Request body exceeds limit"}, status_code=413)(
                scope, receive, send
            )


app.add_middleware(BodyLimit)
app.add_middleware(LocalBoundary)


def authorize(authorization: Annotated[str | None, Header()] = None):
    if not is_authorized(authorization):
        raise HTTPException(
            401, "Valid bearer token required", headers={"WWW-Authenticate": "Bearer"}
        )


@app.get("/health")
def health():
    return {"status": "ok", "version": "0.1.0", "mode": "spike", "device": "cpu"}


@app.get("/")
def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/v1/examples/{name}/{variant}", dependencies=[Depends(authorize)])
def example(name: str, variant: str):
    if name not in KINDS or variant not in {"schema", "native", "scanned", "mixed"}:
        raise HTTPException(404, "Unknown synthetic example")
    path = EXAMPLES / (
        f"schemas/{name}.json" if variant == "schema" else f"pdfs/{name}-{variant}.pdf"
    )
    if not path.exists():
        raise HTTPException(404, "Generate examples first: python -m evals.generate")
    return FileResponse(path)


@app.post("/v1/extract", dependencies=[Depends(authorize)])
async def extract(
    pdf: Annotated[UploadFile, File()], schema_text: Annotated[str, Form(alias="schema")]
):
    try:
        if len(schema_text.encode()) > MAX_SCHEMA_BYTES:
            raise SchemaError("Schema exceeds 128 KiB")
        parsed = compile_schema(json.loads(schema_text))
    except (json.JSONDecodeError, SchemaError, RecursionError) as exc:
        await pdf.close()
        raise HTTPException(
            422, str(exc) if not isinstance(exc, RecursionError) else "Schema nesting too deep"
        ) from exc
    return await uploaded_result(pdf, parsed)


@app.post("/v1/extract-best-effort", dependencies=[Depends(authorize)])
async def best_effort(
    document: Annotated[UploadFile, File()],
    schema_text: Annotated[str | None, Form(alias="schema")] = None,
    template: Annotated[str | None, Form()] = None,
    use_model: Annotated[bool, Form()] = False,
):
    try:
        if any(
            v is not None and len(v.encode()) > MAX_SCHEMA_BYTES for v in (schema_text, template)
        ):
            raise SchemaError("Schema/template exceeds 128 KiB")
        if (schema_text is None) == (template is None):
            raise SchemaError("Supply exactly one schema or template")
        parsed = request_schema(
            schema=json.loads(schema_text) if schema_text is not None else None,
            template=json.loads(template) if template is not None else None,
        )
    except (ValueError, RecursionError) as exc:
        await document.close()
        raise HTTPException(422, "Invalid schema/template: " + str(exc)) from exc
    model_dir = os.environ.get("DOCJSON_MODEL_DIR") if use_model else None
    if use_model and not model_dir:
        await document.close()
        raise HTTPException(
            503, "Local model is not configured; set DOCJSON_MODEL_DIR on the server"
        )
    return await uploaded_result(document, parsed, best_effort=True, model_dir=model_dir)


async def uploaded_result(pdf, parsed, **worker_options):
    if not slots.acquire(blocking=False):
        await pdf.close()
        raise HTTPException(
            429, "Both extraction slots are busy; try again shortly", headers={"Retry-After": "5"}
        )
    try:
        with tempfile.TemporaryDirectory(prefix="docjson-upload-") as folder:
            path = Path(folder) / "document.pdf"
            size = 0
            with path.open("wb") as stream:
                while chunk := await pdf.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_PDF_BYTES:
                        raise HTTPException(413, "Document exceeds 25 MiB")
                    stream.write(chunk)
            return await run_in_threadpool(run_isolated, path, parsed, **worker_options)
    except DocumentError as exc:
        raise HTTPException(422, str(exc)) from exc
    except WorkerError as exc:
        raise HTTPException(504 if "timed out" in str(exc) else 500, str(exc)) from exc
    finally:
        slots.release()
        await pdf.close()
