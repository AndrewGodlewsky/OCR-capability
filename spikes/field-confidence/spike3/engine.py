"""Pinned unpublished loopback transport to a local, offline llama.cpp process."""

import base64
import json
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import contextmanager

from .contract import loads


def request(route, data=None, timeout=480):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    body = None if data is None else json.dumps(data, allow_nan=False).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:18083" + route, data=body, headers={"Content-Type": "application/json"}
    )
    with opener.open(req, timeout=timeout) as response:
        raw = response.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("oversized engine response")
    return loads(raw)


def generation_request(images, template, instructions):
    if not 1 <= len(images) <= 3:
        raise ValueError("one to three page images per call required")
    for encoded in images:
        base64.b64decode(encoded, validate=True)
    return {
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + encoded}}
                    for encoded in images
                ],
            }
        ],
        "chat_template_kwargs": {
            "template": json.dumps(template, ensure_ascii=False),
            "instructions": instructions,
            "enable_thinking": False,
        },
        "temperature": 0,
        "seed": 42,
        "max_tokens": 4096,
        "stream": False,
        "cache_prompt": False,
    }


def validate_generation(response):
    choice = response["choices"][0]
    if choice.get("finish_reason") != "stop":
        raise ValueError("incomplete model generation")
    value = loads(choice["message"]["content"])
    if not isinstance(value, dict):
        raise ValueError("model output must be a JSON object")
    return value


class Engine:
    def generate(self, images, template, instructions):
        body = generation_request(images, template, instructions)
        started = time.monotonic()
        response = request("/v1/chat/completions", body)
        return {"response": response, "seconds": time.monotonic() - started}


@contextmanager
def local_engine(gpu=False):
    args = [
        "/engine/llama-server",
        "-m",
        "/models/NuExtract3-Q8_0.gguf",
        "--mmproj",
        "/models/mmproj-NuExtract3-BF16.gguf",
        "--gpu-layers",
        "99" if gpu else "0",
        "--ctx-size",
        "16384",
        "--parallel",
        "1",
        "--threads",
        "4",
        "--threads-batch",
        "4",
        "--host",
        "127.0.0.1",
        "--port",
        "18083",
        "--no-context-shift",
        "--no-warmup",
        "--jinja",
        "--batch-size",
        "512",
        "--ubatch-size",
        "128",
    ]
    if not gpu:
        args += ["--no-mmproj-offload"]
    process = subprocess.Popen(args, stdout=subprocess.DEVNULL)
    try:
        start = time.monotonic()
        while time.monotonic() - start < 120:
            if process.poll() is not None:
                raise RuntimeError(f"engine startup failed ({process.returncode})")
            try:
                request("/health", timeout=1)
                break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.25)
        else:
            raise TimeoutError("engine initialization exceeded 120 seconds")
        yield Engine()
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
