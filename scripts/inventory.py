"""Record installed Python package licenses and bundled OCR artifact hashes."""

import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path


def main():
    root = Path("docs/licenses")
    root.mkdir(parents=True, exist_ok=True)
    packages = []
    for dist in sorted(metadata.distributions(), key=lambda d: d.metadata["Name"].lower()):
        m = dist.metadata
        license_text = (
            m.get("License-Expression") or m.get("License") or "See package license files"
        )
        packages.append(
            {
                "name": m["Name"],
                "version": dist.version,
                "license_metadata": license_text,
                "license_classifiers": [
                    c for c in m.get_all("Classifier", []) if c.startswith("License")
                ],
                "license_files": [
                    str(p)
                    for p in dist.files or []
                    if "license" in str(p).lower() or "copying" in str(p).lower()
                ],
            }
        )
    (root / "python-packages.json").write_text(
        json.dumps(packages, indent=2) + "\n", encoding="utf-8"
    )
    dist = metadata.distribution("rapidocr-onnxruntime")
    artifacts = []
    for file in dist.files or []:
        if str(file).endswith(".onnx"):
            path = Path(dist.locate_file(file))
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            artifacts.append({"path": str(file), "sha256": digest, "bytes": path.stat().st_size})
    Path("docs/models").mkdir(parents=True, exist_ok=True)
    Path("docs/models/rapidocr.json").write_text(
        json.dumps(
            {"distribution": "rapidocr-onnxruntime", "version": dist.version, "models": artifacts},
            indent=2,
        )
        + "\n"
    )
    print(f"Inventoried {len(packages)} Python packages and {len(artifacts)} bundled OCR models")


if __name__ == "__main__":
    main()
