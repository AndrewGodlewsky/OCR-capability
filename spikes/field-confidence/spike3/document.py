"""Render local pages and retain independent native/OCR words in image coordinates."""

import csv
import hashlib
import io
import subprocess
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium


def canonical_words(words):
    result, texts, offset = [], [], 0
    for item in words:
        text = item["text"].strip()
        if not text or any(not 0 <= v <= 1 for v in item["bbox"]):
            continue
        result.append({**item, "text": text, "start": offset, "end": offset + len(text)})
        texts.append(text)
        offset += len(text) + 1
    return {"text": " ".join(texts), "words": result}


def ocr_words(image, size):
    result = subprocess.run(
        ["tesseract", str(image), "stdout", "-l", "eng", "--psm", "3", "tsv"],
        capture_output=True,
        timeout=45,
        check=True,
    )
    if len(result.stdout) > 4 * 1024 * 1024:
        raise ValueError("OCR output too large")
    words = []
    for row in csv.DictReader(io.StringIO(result.stdout.decode("utf-8")), delimiter="\t"):
        if row.get("level") != "5" or not row.get("text", "").strip():
            continue
        x, y, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
        words.append(
            {
                "text": row["text"],
                "bbox": [x / size[0], y / size[1], (x + w) / size[0], (y + h) / size[1]],
                "ocr_score": float(row["conf"]) / 100,
            }
        )
    return canonical_words(words)


def read_document(path, output, ocr=True):
    path, output = Path(path), Path(output)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 25 * 1024 * 1024:
        raise ValueError("regular local PDF of at most 25 MiB required")
    with path.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise ValueError("PDF required")
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    output.mkdir(parents=True, exist_ok=False)
    pages = []
    with pdfium.PdfDocument(path) as rendered, pdfplumber.open(path) as native:
        if not 1 <= len(rendered) <= 64:
            raise ValueError("one to 64 pages required")
        for index in range(len(rendered)):
            page = rendered[index]
            width, height = page.get_size()
            if width * height * (160 / 72) ** 2 > 10_000_000:
                raise ValueError("page exceeds ten megapixels")
            bitmap = page.render(scale=160 / 72)
            image = bitmap.to_pil().convert("RGB")
            filename = output / f"page-{index + 1}.png"
            image.save(filename)
            size = list(image.size)
            image.close()
            bitmap.close()
            page.close()
            readers = {}
            pdf_page = native.pages[index]
            # Cropped/rotated PDF coordinate systems need an explicit transform. OCR
            # is already in rendered-pixel space; do not fabricate native provenance.
            native_aligned = (
                pdf_page.rotation == 0
                and tuple(pdf_page.cropbox) == tuple(pdf_page.mediabox)
                and pdf_page.bbox[0] == 0
                and pdf_page.bbox[1] == 0
                and abs(pdf_page.width - width) < 0.01
                and abs(pdf_page.height - height) < 0.01
            )
            if native_aligned:
                words = [
                    {
                        "text": w["text"],
                        "bbox": [
                            w["x0"] / width,
                            w["top"] / height,
                            w["x1"] / width,
                            w["bottom"] / height,
                        ],
                    }
                    for w in pdf_page.extract_words()
                ]
                readers["native"] = canonical_words(words)
            issues = []
            if ocr:
                try:
                    readers["ocr"] = ocr_words(filename, size)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    issues.append("ocr_failed:" + type(exc).__name__)
            pages.append(
                {
                    "number": index + 1,
                    "image": str(filename),
                    "image_size": size,
                    "pdf_size": [width, height],
                    "rotation": pdf_page.rotation,
                    "cropbox": list(pdf_page.cropbox),
                    "readers": readers,
                    "issues": issues,
                    "native_coordinates_verified": native_aligned,
                }
            )
    return {"source_sha256": digest, "pages": pages, "complete": False}
