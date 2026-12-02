import hashlib
import json
import time
from pathlib import Path

from .extraction import extract
from .recognition import recognize, recognize_image
from .schema import compile_schema


def run_pipeline(pdf: Path, schema: dict, *, input_image=False, collect_candidates=False) -> dict:
    start = time.perf_counter()
    schema = compile_schema(schema)
    document = recognize_image(pdf) if input_image else recognize(pdf)
    result = extract(document, schema, collect_candidates=collect_candidates)
    result["pages"] = [
        {
            "number": p.number,
            "text": p.text,
            "engine": p.engine,
            "width": p.width,
            "height": p.height,
        }
        for p in document.pages
    ]
    result["metadata"] = {
        "pipeline_version": "0.1.0",
        "extractor": "labels-and-tables",
        "device": "cpu",
        "document_sha256": hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),
        "schema_sha256": hashlib.sha256(json.dumps(schema, sort_keys=True).encode()).hexdigest(),
        "page_count": len(document.pages),
        "seconds": round(time.perf_counter() - start, 3),
        "scope": "synthetic spike; acceptance is not a guarantee of factual correctness",
    }
    return result
