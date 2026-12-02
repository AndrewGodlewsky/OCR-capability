"""Controlled acquisition degradations of frozen originals; never independent source samples."""

import argparse
import copy
import json
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageFilter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .catalogue import digest, file_digest, validate_case

SOURCES = ["invoice-examplepdf", "invoice-tcpdf", "logistics-ovrseas-bill"]


def rasterize(source, destination, mode):
    dpi = 150 if mode == "lowres" else 216
    output = canvas.Canvas(str(destination), invariant=1)
    with pdfium.PdfDocument(str(source)) as document:
        for page in document:
            width, height = page.get_size()
            bitmap = page.render(scale=dpi / 72)
            image = bitmap.to_pil().convert("RGB").copy()
            bitmap.close()
            page.close()
            if mode == "lowres":
                image = image.convert("L").filter(ImageFilter.GaussianBlur(0.6)).convert("RGB")
            elif mode == "rotated":
                image = image.transpose(Image.Transpose.ROTATE_270)
                width, height = height, width
            output.setPageSize((width, height))
            output.drawImage(ImageReader(image), 0, 0, width=width, height=height)
            output.showPage()
    output.save()


def create(source_manifest, destination):
    if destination.exists():
        raise ValueError("Variant freeze already exists; use a new version")
    original = json.loads(source_manifest.read_text(encoding="utf-8"))
    if digest(original["cases"]) != original["case_set_sha256"]:
        raise ValueError("Frozen catalogue has changed")
    for case in original["cases"]:
        validate_case(case)
    cases = []
    folder = Path("artifacts/public-pdfs/variants") / destination.stem
    folder.mkdir(parents=True, exist_ok=False)
    for case in original["cases"]:
        if case["id"] not in SOURCES:
            continue
        for mode in ["scan216", "lowres", "rotated"]:
            variant = copy.deepcopy(case)
            variant["id"] += "--" + mode
            target = folder / (variant["id"] + ".pdf")
            rasterize(Path(case["file"]), target, mode)
            variant["parent_id"] = case["id"]
            variant["file"] = target.as_posix()
            variant["sha256"] = file_digest(target)
            variant["variant"] = mode
            variant["source_features"] = list(variant["features"])
            variant["features"] = [f for f in variant["features"] if f != "native_text"]
            variant["features"] += ["raster_only", "controlled_" + mode]
            variant["annotation_status"] = "inherited_from_verified_original_same_values"
            cases.append(variant)
    # Isolate a real invoice from a long public packet without counting it as another source.
    packet = next(c for c in original["cases"] if c["id"] == "complex-epa-redacted")
    single = copy.deepcopy(packet)
    single["id"] += "--page2"
    target = folder / (single["id"] + ".pdf")
    with pdfium.PdfDocument(packet["file"]) as source, pdfium.PdfDocument.new() as doc:
        doc.import_pages(source, [1])
        doc.save(str(target))
    single.update(
        {
            "parent_id": packet["id"],
            "file": target.as_posix(),
            "sha256": file_digest(target),
            "pages": 1,
            "variant": "page_extract",
            "cohort": "standalone",
            "features": [
                "public_actual",
                "redacted",
                "raster_dominated",
                "page_extraction",
                "checked_business_category",
            ],
        }
    )
    for entry in single["evidence"]:
        assert entry["page"] == 2
        entry["page"] = 1
    cases.append(single)
    report = {
        **{k: v for k, v in original.items() if k != "cases"},
        "parent_manifest": source_manifest.as_posix(),
        "cases": cases,
        "case_set_sha256": digest(cases),
        "note": "Controlled variants, not new independent original documents. Inherited gold verified against source pages.",
    }
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(
        f"Created {len(cases)} variants from {len({c['source_group'] for c in cases})} source originals"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("bench/frozen.json"))
    parser.add_argument("--out", type=Path, default=Path("bench/variants-frozen.json"))
    args = parser.parse_args()
    create(args.manifest, args.out)
