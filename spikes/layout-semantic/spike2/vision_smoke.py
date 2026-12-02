"""Two-image fictional control; raw readings only, not a grounded extraction arm."""

import base64
import hashlib
import json
import time
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from .assets import verify
from .engine import check_budget, local_engine, request


def main():
    started = time.monotonic()
    manifest_hash = verify(Path("/app/trusted-assets.json"), Path("/models"), "qwen")
    cases = []
    with local_engine("qwen"):
        for identifier in ("RED-9172", "BLUE-4836"):
            picture = Image.new("RGB", (1000, 400), "white")
            draw = ImageDraw.Draw(picture)
            draw.text((40, 60), "FICTIONAL INVOICE", fill="black", font_size=48)
            draw.text((40, 160), "Invoice number: " + identifier, fill="black", font_size=48)
            image = BytesIO()
            picture.save(image, format="PNG")
            image_bytes = image.getvalue()
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": 'Return only JSON with one string key "invoice_number" containing the invoice number printed in this image.',
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": "data:image/png;base64,"
                                + base64.b64encode(image_bytes).decode()
                            },
                        },
                    ],
                }
            ]
            body = {"messages": messages, "temperature": 0, "max_tokens": 256, "seed": 42}
            preflight = request("/v1/chat/completions/input_tokens", body)
            count = preflight.get("input_tokens")
            check_budget(count)
            response = request("/v1/chat/completions", body)
            content = response["choices"][0]["message"]["content"]
            try:
                observed = json.loads(content)
            except ValueError:
                observed = None
            cases.append(
                {
                    "expected": identifier,
                    "raw_response": response,
                    "exact_json": observed == {"invoice_number": identifier},
                    "image_sha256": hashlib.sha256(image_bytes).hexdigest(),
                    "image_size": [1000, 400],
                    "input_tokens": count,
                }
            )
    print(
        json.dumps(
            {
                "payload": None,
                "arm": "qwen-image-use-smoke-only",
                "cases": cases,
                "asset_manifest_sha256": manifest_hash,
                "seconds": time.monotonic() - started,
                "cgroup_peak_bytes": int(Path("/sys/fs/cgroup/memory.peak").read_text()),
                "limits": "Two fictional images; no grounding verifier or benchmark claim",
            }
        )
    )


if __name__ == "__main__":
    main()
