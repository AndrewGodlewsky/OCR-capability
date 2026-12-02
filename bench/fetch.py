"""Explicit setup-only retrieval. Unknown/changed source bytes are never accepted silently."""

import argparse
import json
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from .catalogue import file_digest


def fetch(manifest, root=Path(".")):
    outcomes = []
    asset_root = (root / "artifacts/public-pdfs").resolve()
    for case in manifest["cases"]:
        if case.get("variant", "original") != "original":
            continue
        path = (root / case["file"]).resolve()
        if not path.is_relative_to(asset_root):
            raise ValueError("Source path must stay under artifacts/public-pdfs")
        if urlparse(case["source_url"]).scheme not in {"https", "http"}:
            raise ValueError("Only public HTTP(S) source URLs are supported")
        if path.exists():
            if file_digest(path) != case["sha256"]:
                raise ValueError(f"Existing source hash mismatch: {case['id']}")
            outcomes.append({"id": case["id"], "status": "cached_verified"})
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".pdf.part")
        try:
            request = urllib.request.Request(
                case["source_url"], headers={"User-Agent": "DocJSON-public-benchmark/1.0"}
            )
            with (
                urllib.request.urlopen(request, timeout=45) as response,
                temporary.open("wb") as target,
            ):
                size = 0
                while chunk := response.read(1024 * 1024):
                    size += len(chunk)
                    if size > 25 * 1024 * 1024:
                        raise ValueError("Downloaded document exceeds 25 MiB")
                    target.write(chunk)
            if file_digest(temporary) != case["sha256"]:
                raise ValueError("Source bytes changed: do not reuse frozen labels")
            temporary.replace(path)
            outcomes.append({"id": case["id"], "status": "downloaded_verified"})
        except Exception as exc:
            outcomes.append({"id": case["id"], "status": "failed", "error": str(exc)})
        finally:
            temporary.unlink(missing_ok=True)
    return outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("bench/frozen.json"))
    args = parser.parse_args()
    results = fetch(json.loads(args.manifest.read_text(encoding="utf-8")))
    print(json.dumps(results, indent=2))
    raise SystemExit(1 if any(r["status"] == "failed" for r in results) else 0)
