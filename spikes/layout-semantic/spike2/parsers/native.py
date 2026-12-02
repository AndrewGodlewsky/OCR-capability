"""Native PDF control. Raster regions remain explicitly unread."""

from pathlib import Path

import pdfplumber

from ..assets import digest


def admit_pdf(path):
    if not isinstance(path, Path) or not path.is_file() or path.is_symlink():
        raise ValueError("a regular local PDF path is required")
    if path.stat().st_size > 25 * 1024 * 1024:
        raise ValueError("PDF exceeds 25 MiB")
    with path.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise ValueError("input is not a PDF")


def read_document(path: Path, config: dict) -> dict:
    admit_pdf(path)
    pages, elements = [], []
    with pdfplumber.open(path) as pdf:
        if not 1 <= len(pdf.pages) <= 50:
            raise ValueError("PDF requires 1–50 pages")
        for number, page in enumerate(pdf.pages, 1):
            if page.width * page.height * 9 > 20_000_000:
                raise ValueError("page exceeds 20 megapixels at 216 DPI")
            chunks, offset = [], 0
            for index, word in enumerate(page.extract_words()):
                text = word["text"]
                elements.append(
                    {
                        "id": f"p{number}-w{index}",
                        "page": number,
                        "text": text,
                        "start": offset,
                        "end": offset + len(text),
                        "origin": "native",
                        "bbox": [
                            word["x0"] / page.width,
                            word["top"] / page.height,
                            word["x1"] / page.width,
                            word["bottom"] / page.height,
                        ],
                    }
                )
                chunks.append(text)
                offset += len(text) + 1
            regions = [
                [
                    im["x0"] / page.width,
                    im["top"] / page.height,
                    im["x1"] / page.width,
                    im["bottom"] / page.height,
                ]
                for im in page.images
            ]
            pages.append(
                {
                    "id": number,
                    "width": page.width,
                    "height": page.height,
                    "rotation": page.rotation,
                    "cropbox": list(page.cropbox),
                    "text": " ".join(chunks),
                    "image_regions": regions,
                    "coverage": "needs_ocr" if regions or not chunks else "native_text_only",
                }
            )
    return {
        "version": 1,
        "provider": "native",
        "source_sha256": digest(path),
        "pages": pages,
        "elements": elements,
        "tables": [],
        "payload": None,
        "complete": False,
        "issues": ["native_control_does_not_certify_coverage"],
    }
