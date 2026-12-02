"""Setup-only downloader. Never imported by runtime requests."""

import argparse
import os
import re
import tempfile
import urllib.request
from pathlib import Path

from .assets import digest, entries, local_path, verify


def valid_url(url: str) -> bool:
    return bool(
        re.fullmatch(r"https://huggingface\.co/[\w.-]+/[\w.-]+/resolve/[0-9a-f]{40}/[\w./-]+", url)
    )


def fetch(item: dict, root: Path) -> Path:
    path = local_path(root, item["path"])
    if path.exists():
        if path.stat().st_size != item["size"] or digest(path) != item["sha256"]:
            raise ValueError(f"existing asset differs; preserve and investigate: {item['path']}")
        return path
    if not valid_url(item["url"]):
        raise ValueError("asset URL must pin a publisher revision")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
            temporary = Path(output.name)
            count = 0
            with urllib.request.urlopen(item["url"], timeout=60) as response:
                while chunk := response.read(1024 * 1024):
                    count += len(chunk)
                    if count > item["size"]:
                        raise ValueError("asset download exceeds manifest size")
                    output.write(chunk)
        if count != item["size"] or digest(temporary) != item["sha256"]:
            raise ValueError("downloaded asset does not match independent manifest")
        # A competing setup must not replace local data between verification and publication.
        os.link(temporary, path)
        return path
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--provider", required=True)
    args = parser.parse_args()
    selected, _ = entries(args.manifest, args.provider)
    for item in selected:
        print(f"Verify/provision {item['path']}", flush=True)
        fetch(item, args.root)
    print("Verified manifest:", verify(args.manifest, args.root, args.provider))


if __name__ == "__main__":
    main()
