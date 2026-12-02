"""Pinned local llama.cpp transport; address and executables are never caller supplied."""

import json
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import contextmanager


def check_budget(count):
    if type(count) is not int or not 0 <= count <= 6144:
        raise ValueError("input token budget exceeded or unavailable")
    return 2048


def request(route, data=None, timeout=540):
    # No proxy discovery: this is the one unpublished endpoint inside a --network none namespace.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    body = None if data is None else json.dumps(data, allow_nan=False).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:18081" + route, data=body, headers={"Content-Type": "application/json"}
    )
    with opener.open(req, timeout=timeout) as response:
        raw = response.read(4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("engine response too large")
    return json.loads(raw)


@contextmanager
def local_engine(provider):
    files = {
        "nuextract": ("NuExtract-2.0-2B-Q8_0.gguf", "mmproj-BF16.gguf"),
        "qwen": ("Qwen3VL-2B-Instruct-Q8_0.gguf", "mmproj-Qwen3VL-2B-Instruct-F16.gguf"),
    }
    decoder, projector = files[provider]
    args = [
        "/engine/llama-server",
        "-m",
        f"/models/{provider}/{decoder}",
        "--mmproj",
        f"/models/{provider}/{projector}",
        "--no-mmproj-offload",
        "--gpu-layers",
        "0",
        "--ctx-size",
        "8192",
        "--parallel",
        "1",
        "--threads",
        "4",
        "--threads-batch",
        "4",
        "--host",
        "127.0.0.1",
        "--port",
        "18081",
        "--no-context-shift",
        "--no-warmup",
    ]
    process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=None)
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
        yield
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def token_count(prompt):
    tokens = request("/tokenize", {"content": prompt, "add_special": True})["tokens"]
    return len(tokens)


def generate(prompt):
    budget = check_budget(token_count(prompt))
    response = request(
        "/completion",
        {
            "prompt": prompt,
            "n_predict": budget,
            "temperature": 0,
            "seed": 42,
            "cache_prompt": False,
            "stream": False,
        },
    )
    return response
