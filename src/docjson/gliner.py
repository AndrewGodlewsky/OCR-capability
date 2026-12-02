"""Optional local GLiNER2 experiment. Suggestions never authorize publication."""

import hashlib
import json
import math
import os
import time
from pathlib import Path

from .schema import compile_schema, kind, pointer


def verify_bundle(root):
    root = Path(root).resolve()
    manifest = root / "bundle-manifest.json"
    if not manifest.is_file():
        raise ValueError("Local model bundle manifest missing; run scripts/download_model.py")
    data = json.loads(manifest.read_text())
    trusted = json.loads(Path(__file__).with_name("trusted-model.json").read_text())
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("files"), list)
        or not all(
            isinstance(item, dict) and isinstance(item.get("path"), str) for item in data["files"]
        )
        or {**data, "files": sorted(data["files"], key=lambda item: item["path"])}
        != {**trusted, "files": sorted(trusted["files"], key=lambda item: item["path"])}
    ):
        raise ValueError("Model bundle hashes do not match the trusted application manifest")
    allowed = {item["path"] for item in trusted["files"]} | {"bundle-manifest.json"}
    for path in root.rglob("*"):
        if ".cache" in path.relative_to(root).parts:
            continue  # Download metadata is never used by the model loader.
        if path.is_symlink() or (
            path.is_file() and path.relative_to(root).as_posix() not in allowed
        ):
            raise ValueError("Unexpected file in trusted model bundle")
    for item in data["files"]:
        path = (root / item["path"]).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"Missing local model file: {item['path']}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != item["sha256"]:
            raise ValueError(f"Model hash mismatch: {item['path']}")
    required = {"config.json", "encoder_config/config.json", "tokenizer.json", "model.safetensors"}
    if not required.issubset({f["path"] for f in data["files"]}):
        raise ValueError("Model manifest is incomplete")
    return data


def grounded_spans(text, result):
    grounded = []
    for values in result.get("entities", {}).values():
        for value in values:
            start, end = value.get("start"), value.get("end")
            score = value.get("confidence")
            if (
                isinstance(start, int)
                and isinstance(end, int)
                and 0 <= start < end <= len(text)
                and text[start:end] == value.get("text")
                and isinstance(score, (int, float))
                and math.isfinite(score)
                and 0 <= score <= 1
            ):
                grounded.append(value)
    return grounded


class LocalGLiNER:
    def __init__(self, root):
        self.manifest = verify_bundle(root)
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        import torch
        from gliner2 import GLiNER2
        from huggingface_hub import constants
        from transformers.utils import is_offline_mode

        if not constants.HF_HUB_OFFLINE or not is_offline_mode():
            raise ValueError(
                "Offline flags were initialized too late; start a fresh docjson process"
            )

        torch.set_num_threads(2)
        self.model = GLiNER2.from_pretrained(
            str(Path(root).resolve()),
            map_location="cpu",
            local_files_only=True,
            attention_backend="standard",
        )
        self.model.eval()

    def predict(self, text, description, label="value"):
        schema = self.model.create_schema().entities({label: description})
        encoded = self.model.processor.transform_record(text, schema)
        if len(encoded.input_ids) > 512:
            raise ValueError("GLiNER2 input exceeds 512 encoded tokens; split the source window")
        result = self.model.extract_entities(
            text,
            {label: description},
            include_spans=True,
            include_confidence=True,
            max_len=None,
            threshold=0.5,
        )
        return grounded_spans(text, result)


def suggest(pages, schema, model_dir, *, prefer_highest_score=False):
    """Return scalar suggestions over bounded overlapping windows, with exact source offsets."""
    compile_schema(schema)
    fields = []
    skipped = []

    def visit(node, path=""):
        for key, spec in node["properties"].items():
            p = pointer(path, key)
            if kind(spec) == "object":
                visit(spec, p)
            elif kind(spec) == "array":
                skipped.append(
                    {"path": p, "reason": "Repeated records use the separate table baseline"}
                )
            else:
                description = spec.get("description", spec.get("title", key))
                if len(description) > 500:
                    raise ValueError("Model field descriptions must be <= 500 characters")
                fields.append((p, description))

    visit(schema)
    if len(fields) > 20 or len(pages) > 10 or sum(len(p["text"]) for p in pages) > 25_000:
        raise ValueError(
            "Model experiment is limited to 20 scalar fields, 10 pages, and 25,000 source characters"
        )
    start_time = time.perf_counter()
    model = LocalGLiNER(model_dir)
    suggestions = []
    failures = []
    seen = {}
    for page in pages:
        text = page["text"]
        for start in range(0, len(text), 600):
            end = min(start + 800, len(text))
            window = text[start:end]
            for path, description in fields:
                try:
                    values = model.predict(window, description, path.strip("/").replace("/", " "))
                except ValueError as exc:
                    failures.append(
                        {
                            "path": path,
                            "page": page["number"],
                            "window_start": start,
                            "reason": str(exc),
                        }
                    )
                    continue
                for value in values:
                    a, b = start + value["start"], start + value["end"]
                    key = (path, page["number"], a, b)
                    if key in seen:
                        prior = suggestions[seen[key]]
                        if prefer_highest_score and value["confidence"] > prior["model_score"]:
                            prior["model_score"] = value["confidence"]
                        continue
                    seen[key] = len(suggestions)
                    suggestions.append(
                        {
                            "path": path,
                            "page": page["number"],
                            "start": a,
                            "end": b,
                            "text": text[a:b],
                            "model_score": value["confidence"],
                            "requires_review": True,
                        }
                    )
    return {
        "status": "experimental_suggestions",
        "payload": None,
        "suggestions": suggestions,
        "skipped": skipped,
        "window_failures": failures,
        "seconds": round(time.perf_counter() - start_time, 3),
        "model_repo": model.manifest["repo"],
        "revision": model.manifest["revision"],
        "device": "cpu",
        "score_is_calibrated_probability": False,
        "proposal_threshold": 0.5,
        "overlap_score_policy": "maximum" if prefer_highest_score else "first",
        "limitations": "Scalar candidates only; bounded windows do not prove full field or document coverage.",
    }
