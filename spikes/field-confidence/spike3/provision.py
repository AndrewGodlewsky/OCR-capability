"""Explicit setup-only download; never imported by a document worker."""

import argparse
import hashlib
import json
import os
import urllib.request
from pathlib import Path

from .assets import verify_assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("models/spike3"))
    args = parser.parse_args()
    manifest = Path(__file__).resolve().parents[1] / "trusted-assets.json"
    records = json.loads(manifest.read_text())["files"]
    args.out.mkdir(parents=True, exist_ok=True)
    for record in records:
        target = args.out / record["path"]
        if target.exists():
            with target.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == record["sha256"]:
                    print(f"Verified existing {target.name}", flush=True)
                    continue
            raise ValueError(
                f"Existing file differs; preserve it and choose a new directory: {target}"
            )
        temporary = target.with_suffix(target.suffix + ".partial")
        print(f"Setup download: {target.name} ({record['size']} bytes)", flush=True)
        digest = hashlib.sha256()
        size = 0
        with (
            urllib.request.urlopen(record["url"], timeout=120) as response,
            temporary.open("xb") as stream,
        ):
            while chunk := response.read(8 * 1024 * 1024):
                size += len(chunk)
                if size > record["size"]:
                    raise ValueError("download exceeds pinned size")
                stream.write(chunk)
                digest.update(chunk)
        if size != record["size"] or digest.hexdigest() != record["sha256"]:
            raise ValueError(f"Download mismatch retained at {temporary}")
        os.replace(temporary, target)
    verify_assets(manifest, args.out)
    print("All model artifacts match independent trust anchors.")


if __name__ == "__main__":
    main()
