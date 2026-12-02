"""Local recognition, one page at a time. Call inside an isolated worker process."""

from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

MAX_PDF_BYTES = 25 * 1024 * 1024
MAX_PAGES = 50
MAX_PIXELS = 20_000_000


class DocumentError(ValueError):
    pass


@dataclass
class Word:
    text: str
    bbox: tuple[float, float, float, float]
    confidence: float = 1.0
    start: int = 0
    end: int = 0


@dataclass
class Line:
    words: list[Word]
    text: str = ""
    start: int = 0


@dataclass
class Page:
    number: int
    width: float
    height: float
    engine: str
    lines: list[Line]
    text: str = ""


@dataclass
class Document:
    pages: list[Page]
    issues: list[dict] = field(default_factory=list)


def group_words(words):
    lines = []
    for word in sorted(words, key=lambda w: ((w.bbox[1] + w.bbox[3]) / 2, w.bbox[0])):
        center = (word.bbox[1] + word.bbox[3]) / 2
        match = next(
            (
                line
                for line in reversed(lines[-3:])
                if abs(center - (line.words[0].bbox[1] + line.words[0].bbox[3]) / 2) < 5
            ),
            None,
        )
        if match is None:
            lines.append(Line([word]))
        else:
            match.words.append(word)
    for line in lines:
        line.words.sort(key=lambda w: w.bbox[0])
    return lines


def canonicalize(page):
    parts = []
    offset = 0
    for line in page.lines:
        line.start = offset
        line.text = " ".join(w.text for w in line.words)
        for word in line.words:
            word.start = offset
            word.end = offset + len(word.text)
            offset = word.end + 1
        parts.append(line.text)
    page.text = "\n".join(parts)


def create_ocr():
    import onnxruntime

    # The environment control handles pre-init 1DS; this also disables legacy ETW.
    onnxruntime.disable_telemetry_events()
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


def recognize(path: Path) -> Document:
    path = Path(path)
    if path.stat().st_size > MAX_PDF_BYTES:
        raise DocumentError("PDF exceeds 25 MiB")
    with path.open("rb") as stream:
        if not stream.read(1024).lstrip().startswith(b"%PDF-"):
            raise DocumentError("Input is not a PDF")
    pages, issues = [], []
    ocr = None
    try:
        with pdfplumber.open(path) as doc:
            if doc.doc.encryption:
                raise DocumentError("Encrypted PDFs are unsupported")
            if not 1 <= len(doc.pages) <= MAX_PAGES:
                raise DocumentError("PDF must contain 1-50 pages")
            for number, source in enumerate(doc.pages, 1):
                width, height = float(source.width), float(source.height)
                if width <= 0 or height <= 0 or width * height * 9 > MAX_PIXELS:
                    raise DocumentError("Page exceeds the 20 megapixel render budget at 216 DPI")
                native = source.extract_words(x_tolerance=2, y_tolerance=3)
                # shortcut: any raster image triggers full-page OCR; optimize region routing after real-data evaluation.
                use_ocr = bool(source.images) or sum(len(w["text"]) for w in native) < 12
                if use_ocr:
                    import numpy as np
                    import pypdfium2 as pdfium

                    if ocr is None:
                        ocr = create_ocr()
                    with pdfium.PdfDocument(str(path)) as raster_doc:
                        page = raster_doc[number - 1]
                        bitmap = page.render(scale=3)
                        image = np.array(bitmap.to_pil().convert("RGB"))
                        bitmap.close()
                        page.close()
                    words = ocr_words(image, ocr)
                    engine = "rapidocr"
                else:
                    words = [
                        Word(w["text"], (w["x0"], w["top"], w["x1"], w["bottom"])) for w in native
                    ]
                    engine = "pdfplumber"
                if not words:
                    issues.append(
                        {
                            "path": "",
                            "code": "unreadable_page",
                            "message": f"Page {number} has no readable text",
                        }
                    )
                if any(w.confidence < 0.80 for w in words):
                    issues.append(
                        {
                            "path": "",
                            "code": "low_ocr_score",
                            "message": f"Page {number} contains uncertain OCR",
                        }
                    )
                page = Page(number, width, height, engine, group_words(words))
                canonicalize(page)
                if (
                    len(page.text) > 100_000
                    or sum(len(p.text) for p in pages) + len(page.text) > 1_000_000
                ):
                    raise DocumentError("Recognized text exceeds the document budget")
                pages.append(page)
                source.close()
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(f"PDF recognition failed ({type(exc).__name__})") from exc
    return Document(pages, issues)


def ocr_words(image, ocr):
    result, _ = ocr(image)
    words = []
    for box, text, score in result or []:
        # OCR gives text regions. Preserve region evidence; split on whitespace for table association.
        x0, y0 = min(p[0] for p in box) / 3, min(p[1] for p in box) / 3
        x1, y1 = max(p[0] for p in box) / 3, max(p[1] for p in box) / 3
        import re

        for match in re.finditer(r"\S+", text):
            words.append(
                Word(
                    match.group(),
                    (
                        x0 + (x1 - x0) * match.start() / len(text),
                        y0,
                        x0 + (x1 - x0) * match.end() / len(text),
                        y1,
                    ),
                    float(score),
                )
            )
    return words


def recognize_image(path: Path) -> Document:
    """Read a single image directly: no converted private file can outlive a killed worker."""
    import numpy as np
    from PIL import Image, ImageOps, UnidentifiedImageError

    path = Path(path)
    if path.stat().st_size > MAX_PDF_BYTES:
        raise DocumentError("Document exceeds 25 MiB")
    try:
        with Image.open(path, formats=("PNG", "JPEG")) as image:
            if image.format not in {"PNG", "JPEG"} or getattr(image, "n_frames", 1) != 1:
                raise DocumentError("Only single-frame PNG/JPEG images or PDFs are supported")
            if image.width * image.height > MAX_PIXELS:
                raise DocumentError("Image exceeds 20 megapixels")
            oriented = ImageOps.exif_transpose(image).convert("RGBA")
            background = Image.new("RGB", oriented.size, "white")
            background.paste(oriented, mask=oriented.getchannel("A"))
            width, height = background.width / 3, background.height / 3
            words = ocr_words(np.array(background), create_ocr())
        page = Page(1, width, height, "rapidocr", group_words(words))
        canonicalize(page)
        if len(page.text) > 100_000:
            raise DocumentError("Recognized text exceeds the image budget")
        issues = []
        if not words:
            issues.append(
                {"path": "", "code": "unreadable_page", "message": "Image has no readable text"}
            )
        if any(w.confidence < 0.80 for w in words):
            issues.append(
                {"path": "", "code": "low_ocr_score", "message": "Image contains uncertain OCR"}
            )
        return Document([page], issues)
    except UnidentifiedImageError as exc:
        raise DocumentError("Only single-frame PNG/JPEG images or PDFs are supported") from exc
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(f"Image recognition failed ({type(exc).__name__})") from exc
