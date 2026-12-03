"""Confidence identity includes the immutable image and recorded native/OCR runtime."""

import hashlib
import json
from pathlib import Path


def runtime_inventory(root):
    return {
        name: hashlib.sha256((Path(root) / name).read_bytes()).hexdigest()
        for name in ("engine.sha256", "ocr-assets.sha256", "debian-packages.txt")
    }


def confidence_signature(sources, assets, gpu, reread, image, runtime):
    return hashlib.sha256(
        json.dumps(
            {
                "sources": sources,
                "model_assets": assets,
                "gpu": gpu,
                "reread": reread,
                "image": image,
                "runtime": runtime,
            },
            sort_keys=True,
            ensure_ascii=True,
            allow_nan=False,
        ).encode()
    ).hexdigest()
