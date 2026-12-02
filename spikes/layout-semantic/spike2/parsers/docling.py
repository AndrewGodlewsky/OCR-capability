"""Explicit local Docling configuration and loss-aware structure export."""

from pathlib import Path

from ..assets import digest
from .native import admit_pdf


def adapt(data: dict, status: str, source_hash: str) -> dict:
    pages = []
    for key, value in sorted(data["pages"].items(), key=lambda item: int(item[0])):
        pages.append(
            {
                "id": int(key),
                "width": value["size"]["width"],
                "height": value["size"]["height"],
                "text": "",
                "coverage": "unverified",
                "transforms": "docling_export_page_coordinates",
            }
        )
    by_page = {page["id"]: page for page in pages}
    elements, tables, unresolved_texts = [], [], []

    def box(value, page):
        if value is None:
            return None
        origin = value["coord_origin"]
        if origin not in {"TOPLEFT", "BOTTOMLEFT"}:
            raise ValueError("unknown coordinate origin")
        top, bottom = value["t"], value["b"]
        if origin == "BOTTOMLEFT":
            top, bottom = page["height"] - top, page["height"] - bottom
        return [
            value["l"] / page["width"],
            top / page["height"],
            value["r"] / page["width"],
            bottom / page["height"],
        ]

    def append(identifier, text, number, bbox, label):
        page = by_page[number]
        start = len(page["text"])
        page["text"] += text + "\n"
        item = {
            "id": identifier,
            "page": number,
            "text": text,
            "start": start,
            "end": start + len(text),
            "bbox": box(bbox, page),
            "label": label,
            "origin": "docling_native_or_ocr_unresolved",
        }
        elements.append(item)
        return item

    for item in data.get("texts", []):
        invalid = []
        original = item.get("orig")
        for index, prov in enumerate(item.get("prov", [])):
            span = prov.get("charspan")
            if (
                not isinstance(original, str)
                or not isinstance(span, (list, tuple))
                or len(span) != 2
                or any(type(offset) is not int for offset in span)
                or not 0 <= span[0] < span[1] <= len(original)
                or prov.get("page_no") not in by_page
            ):
                invalid.append(index)
                continue
            # Docling offsets refer to orig, not its normalized text representation.
            element = append(
                f"{item['self_ref']}@{index}",
                original[span[0] : span[1]],
                prov["page_no"],
                prov.get("bbox"),
                item["label"],
            )
            element["source_charspan"] = list(span)
            element["source_provenance"] = prov
        if invalid or not item.get("prov"):
            unresolved_texts.append({"item": item, "invalid_provenance_indices": invalid})
    for table in data.get("tables", []):
        # Multi-page source association is not guessed. Preserve raw provenance for later resolution.
        prov = table.get("prov", [])
        cells = []
        for index, cell in enumerate(table["data"]["table_cells"]):
            identifier = f"{table['self_ref']}/cells/{index}"
            item = {
                "id": identifier,
                "text": cell["text"],
                "bbox": None,
                "row_start": cell["start_row_offset_idx"],
                "row_end": cell["end_row_offset_idx"],
                "col_start": cell["start_col_offset_idx"],
                "col_end": cell["end_col_offset_idx"],
                "column_header": cell.get("column_header", False),
            }
            if len(prov) == 1:
                item.update(
                    append(
                        identifier, cell["text"], prov[0]["page_no"], cell.get("bbox"), "table_cell"
                    )
                )
            cells.append(item)
        tables.append(
            {
                "id": table["self_ref"],
                "provenance": prov,
                "cells": cells,
                "num_rows": table["data"]["num_rows"],
                "num_cols": table["data"]["num_cols"],
                "complete": None,
            }
        )
    issues = [
        "coverage_not_certified",
        "ocr_native_origin_not_resolved",
        "packet_and_row_continuation_not_implemented",
    ]
    if status != "success":
        issues.append(status)
    if unresolved_texts:
        issues.append("text_provenance_unresolved")
    return {
        "version": 1,
        "provider": "docling",
        "source_sha256": source_hash,
        "pages": pages,
        "elements": elements,
        "unresolved_texts": unresolved_texts,
        "tables": tables,
        "payload": None,
        "complete": False,
        "issues": issues,
    }


def retain_page_ledger(record, geometry):
    record["original_pdf_geometry"] = geometry
    present = {p["id"] for p in record["pages"]}
    for page in geometry:
        if page["page"] not in present:
            record["pages"].append(
                {
                    "id": page["page"],
                    "text": "",
                    "coverage": "failed",
                    "width": page["width"],
                    "height": page["height"],
                }
            )
            record["issues"].append("missing_source_page")
    record["pages"].sort(key=lambda p: p["id"])


def read_document(path: Path, config: dict) -> dict:
    # Caller verifies the independent asset manifest before this function imports any engine.
    admit_pdf(path)
    import pdfplumber
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import (
        LayoutObjectDetectionOptions,
        PdfPipelineOptions,
        TableFormerMode,
        TesseractCliOcrOptions,
    )
    from docling.document_converter import DocumentConverter, PdfFormatOption

    with pdfplumber.open(path) as pdf:
        if not 1 <= len(pdf.pages) <= 50:
            raise ValueError("PDF requires 1–50 pages")
        if any(p.width * p.height * 9 > 20_000_000 for p in pdf.pages):
            raise ValueError("page exceeds 20 megapixels at 216 DPI")
        original_geometry = [
            {
                "page": p.page_number,
                "rotation": p.rotation,
                "width": p.width,
                "height": p.height,
                "cropbox": p.cropbox,
                "mediabox": p.mediabox,
            }
            for p in pdf.pages
        ]
    options = PdfPipelineOptions(
        artifacts_path=Path(config["asset_root"]),
        enable_remote_services=False,
        allow_external_plugins=False,
        do_ocr=True,
        generate_parsed_pages=True,
        do_table_structure=True,
        do_picture_description=False,
        do_picture_classification=False,
        do_code_enrichment=False,
        do_formula_enrichment=False,
        accelerator_options=AcceleratorOptions(num_threads=4, device=AcceleratorDevice.CPU),
        ocr_options=TesseractCliOcrOptions(lang=["eng"], force_full_page_ocr=False),
        layout_options=LayoutObjectDetectionOptions(),
        document_timeout=540,
    )
    options.table_structure_options.mode = TableFormerMode.ACCURATE
    converter = DocumentConverter(
        allowed_formats=[InputFormat.PDF],
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=options),
        },
    )
    result = converter.convert(
        path, max_num_pages=50, max_file_size=25 * 1024 * 1024, raises_on_error=False
    )
    record = adapt(result.document.export_to_dict(), result.status.value, digest(path))
    record["conversion_status"] = result.status.value
    retain_page_ledger(record, original_geometry)
    record["retained_source_cells"] = []
    for page in result.pages:
        parsed = page.parsed_page
        if parsed is None:
            record["issues"].append("parsed_page_unavailable")
            continue
        for ordinal, cell in enumerate(parsed.textline_cells):
            record["retained_source_cells"].append(
                {
                    "id": f"p{page.page_no}/lines/{ordinal}",
                    "page": page.page_no,
                    "upstream_index": cell.index,
                    "text": cell.text,
                    "orig": cell.orig,
                    "origin": "ocr" if cell.from_ocr else "native",
                    "raw_confidence": cell.confidence,
                    "bbox": cell.rect.to_bounding_box()
                    .to_top_left_origin(page.size.height)
                    .model_dump(mode="json"),
                }
            )
    # Exported text/table items do not carry reliable links to these cells. Keep that gap explicit.
    return record
