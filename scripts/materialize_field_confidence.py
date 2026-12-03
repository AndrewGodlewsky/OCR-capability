"""Restore exact fictional benchmark PDFs and labels without platform-dependent rendering."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def materialize(manifest_path, archive_path, out):
    out = Path(out).resolve()
    manifest_bytes = Path(manifest_path).read_bytes()
    manifest = json.loads(manifest_bytes)
    targets = {}
    for case in manifest["cases"]:
        relative = Path(case["file"])
        destination = (out / relative).resolve()
        if (
            relative.is_absolute()
            or not destination.is_relative_to(out)
            or relative.as_posix() in targets
        ):
            raise ValueError("invalid or duplicate frozen path")
        targets[relative.as_posix()] = (case, destination)
    with zipfile.ZipFile(archive_path) as archive:
        if len(archive.namelist()) != len(targets) or set(archive.namelist()) != set(targets):
            raise ValueError("archive differs from frozen manifest")
        out.mkdir(parents=True, exist_ok=False)
        for name, (case, destination) in targets.items():
            if archive.getinfo(name).file_size > 25 * 1024 * 1024:
                raise ValueError("oversized frozen PDF")
            data = archive.read(name)
            if hashlib.sha256(data).hexdigest() != case["pdf_sha256"]:
                raise ValueError("changed frozen PDF")
            destination.parent.mkdir(parents=True)
            destination.write_bytes(data)
            for key in ("schema", "truth"):
                data = (json.dumps(case[key], indent=2, ensure_ascii=False) + "\n").encode()
                if hashlib.sha256(data).hexdigest() != case[key + "_sha256"]:
                    # The frozen generator ran on Windows; retain its exact text newlines.
                    data = data.replace(b"\n", b"\r\n")
                if hashlib.sha256(data).hexdigest() != case[key + "_sha256"]:
                    raise ValueError("changed frozen label/schema")
                (destination.parent / (key + ".json")).write_bytes(data)
        (out / "manifest.json").write_bytes(manifest_bytes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    frozen = Path(__file__).resolve().parents[1] / "bench/field-confidence"
    materialize(frozen / "fictional-v1.json", frozen / "fictional-v1-pdfs.zip", args.out)
    print(f"Restored 48 exact fictional PDFs: {args.out}")
