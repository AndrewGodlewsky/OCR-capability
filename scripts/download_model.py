"""Setup-only network access: fetch one immutable GLiNER2 snapshot and record file hashes."""

import hashlib
import json
from pathlib import Path

from huggingface_hub import snapshot_download

REPO = "fastino/gliner2-base-v1"
REVISION = "f9634218e53580c56edf0de97ca1a7d3f1c2354e"


def main():
    target = Path("models/gliner2-base-v1")
    snapshot_download(
        REPO,
        revision=REVISION,
        local_dir=target,
        allow_patterns=["*.json", "*.safetensors", "*.model", "*.txt", "README.md"],
    )
    files = []
    for path in sorted(target.rglob("*")):
        if path.is_file() and ".cache" not in path.parts and path.name != "bundle-manifest.json":
            files.append(
                {
                    "path": path.relative_to(target).as_posix(),
                    "bytes": path.stat().st_size,
                    "sha256": hashlib.file_digest(path.open("rb"), "sha256").hexdigest(),
                }
            )
    manifest = {
        "repo": REPO,
        "revision": REVISION,
        "license_declaration": "Apache-2.0",
        "files": files,
    }
    (target / "bundle-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    from docjson.gliner import verify_bundle

    verify_bundle(target)  # Setup may download bytes, but cannot rewrite the trust policy.
    print(
        f"Fetched {len(files)} files, {sum(f['bytes'] for f in files):,} bytes at revision {REVISION}"
    )


if __name__ == "__main__":
    main()
