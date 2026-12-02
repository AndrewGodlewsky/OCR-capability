# Docling 2.156.0 source contract for retained evidence

December 2, 2026. This note supports the layout/semantic adapter. It is an API investigation and one fictional-fixture observation, not a benchmark or completeness claim. No public benchmark predictions or implementation files changed.

## Version and observation boundary

Inspected installed Python source inside `docjson-layout-docling:dev`, image `sha256:f27ce16652727ffc933019b18ac829e55a2f726163d6fbacfecfe72bf36e1f41`: Docling **2.156.0**, docling-core **2.109.0**, docling-parse **7.28.0**, pdfplumber **0.11.11**. Containers used `--network none`, read-only root/input/model mounts, UID 10001, all capabilities dropped, no-new-privileges, four CPUs and 4 GiB memory. Model hashes were verified with the existing manifest before engine imports. Only the existing fictional `examples/pdfs/invoice-mixed.pdf` was converted; there was no private input.

Upstream references below are pinned to Docling commit `24b03bbd75eedc45e1213310b076401fe5dd40dd` or dependency version tags. Installed source inspection, rather than assumptions about current documentation, established the APIs. Representative installed source SHA-256:

| File | SHA-256 |
|---|---|
| `docling/pipeline/standard_pdf_pipeline.py` | `665679f523c2a111e224c22527261661e276bf1580e6950e0f4c00545ca246c7` |
| `docling/models/base_ocr_model.py` | `37686acd5b1992553d83aa6b614a6a4f8ec61820208054c2e71ec6c30a179d63` |
| `docling/models/stages/table_structure/table_structure_model.py` | `00004e1b540baf6c4cadc24233ba2733b4d1029f038ac693f3bf3b5f9fd01d7e` |
| `docling_core/types/doc/page.py` | `58a076a5f7035f0307599952c70a8920a595edbb2b919cf436ad089b3713d032` |

## Retain parsed pages with the supported option

Set `PdfPipelineOptions(generate_parsed_pages=True)` before constructing the converter. `result.pages` then retains each `Page.parsed_page`; `result.document.export_to_dict()` alone does not contain that evidence. Default assembly explicitly clears parsed pages. `generate_page_images` controls a different resource. `keep_backend` is an internal pipeline decision, and final unload clears backends regardless; retaining a backend is unnecessary for saved cells. [Pipeline source](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/pipeline/standard_pdf_pipeline.py).

```python
options.generate_parsed_pages = True
result = converter.convert(path, raises_on_error=False)
retained = []
for page in result.pages:
    parsed = page.parsed_page
    retained.append({
        "page_no": page.page_no,
        "size": page.size.model_dump(mode="json") if page.size else None,
        "parsed_page": parsed.export_to_dict() if parsed else None,
    })
```

The option must be set **before** the converter/pipeline is initialized. The snippet assumes `converter` is constructed after the first line. Preserve absent pages and conversion errors as unresolved evidence, rather than dropping them.

## Cell origins and physical identity

`Page.cells` is a read-only view of `parsed_page.textline_cells`. Parsed pages also expose `word_cells`, `char_cells`, and availability flags `has_lines`, `has_words`, `has_chars`. `TextCell` carries `text`, `orig`, `index`, `rect`, `from_ocr`, `confidence`; `PdfTextCell.from_ocr` is fixed false. Collection names do not guarantee physical line granularity. [Page model](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/datamodel/base_models.py), [core cell types](https://github.com/docling-project/docling-core/blob/v2.109.0/docling_core/types/doc/page.py).

Tesseract CLI turns recognized TSV entries into `TextCell(from_ocr=True, confidence=conf/100)`, then merges them into `textline_cells`. The selected path does not populate OCR `word_cells`. OCR postprocessing reindexes surviving lines and filters overlaps; retained output is the merged evidence, not every rejected OCR/native alternative. Full-page replacement can discard native word/character cells. [Tesseract implementation](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/models/stages/ocr/tesseract_ocr_cli_model.py), [merge implementation](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/models/base_ocr_model.py).

Observed fictional mixed conversion: success; page 1 was 612 × 792; retained **57 textline cells (56 OCR, one native)** and **seven word cells (all native)**; backend was `None`. Thus using only `word_cells` would omit the raster document. Native words and their containing native line duplicate the same content. A temporary diagnostic first failed after successful conversion because it used nonexistent `page.predictions.tables`; the corrected rerun completed with `page.predictions.tablestructure`.

Implementation recommendation: serialize both collections for fidelity, but choose one nonduplicating evidence stream for candidate matching. Assign IDs using page, collection and enumeration position; preserve the upstream index separately. Never deduplicate equal text. A line's words may provide finer geometry, but they are not additional independent facts. Raw OCR confidence is not calibrated correctness.

```python
for ordinal, cell in enumerate(parsed.textline_cells):
    bbox = cell.rect.to_bounding_box().to_top_left_origin(page.size.height)
    evidence = {
        "id": f"p{page.page_no}/lines/{ordinal}",
        "upstream_index": cell.index,
        "text": cell.text,
        "orig": cell.orig,
        "origin": "ocr" if cell.from_ocr else "native",
        "rect": cell.rect.model_dump(mode="json"),
        "bbox": bbox.model_dump(mode="json"),
        "raw_confidence": cell.confidence,
    }
```

## Coordinates, crop and rotation

Retain `parsed.dimension.model_dump(mode="json")`: it contains `angle`, four-corner `rect`, `boundary_type`, and crop/media/art/bleed/trim boxes. Keep page size and every object's coordinate origin. Use the library's rectangle-to-bounding-box conversion rather than assuming rectangle corner order. The selected backend converts native cells to top-left coordinates; geometry itself can remain bottom-left. [Backend implementation](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/backend/docling_parse_backend.py).

This is sufficient to preserve reported geometry, not to certify arbitrary PDF-to-image transforms. Core width/height derive from `crop_bbox`. OCR rectangles are mapped back through crop offset, scale and OCR orientation internally. When native parsing is skipped, OCR can create synthetic geometry with angle zero and full-page boxes; source explicitly documents this limitation. Keep original PDF crop/rotation metadata separately if that transformation is required, and test nonzero crop origins and rotated pages before claiming alignment. The observed fixture had angle zero and identical full-page crop/media boxes. [Geometry types](https://github.com/docling-project/docling-core/blob/v2.109.0/docling_core/types/doc/page.py), [synthetic geometry limitation](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/models/base_ocr_model.py#L47-L87).

## Tables preserve geometry, not source-cell links

`result.document.tables[*].data.table_cells` contain bbox/text, row/column spans and inclusive-start/exclusive-end offsets, plus header/section flags. They do **not** contain `from_ocr`, source token IDs or individual page numbers. Table-level `prov` supplies page association. `page.predictions.tablestructure.table_map` retains per-page `Table` objects with `page_no`, cluster and cells, useful before document-level assembly obscures association. [Core table definitions](https://github.com/docling-project/docling-core/blob/v2.109.0/docling_core/types/doc/document.py), [table model](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/models/stages/table_structure/table_structure_model.py).

The model builds temporary token IDs, then validates predictions into `TableCell`, losing explicit token links. It separately selects native words and surviving OCR cells; native/OCR indices can collide. Reconstruct links only by same-page geometry plus matching text, recording multiple matches as ambiguous. A table with multiple provenance entries cannot safely assign every cell to the first page. Do not derive physical row identity from a description string or emitted array position alone.

Observed mixed fixture: one table, four rows, five columns, 17 cells. Table provenance bbox was **BOTTOMLEFT**, while its cells were **TOPLEFT**. Normalize each bbox independently. The fixture is distinct from the earlier native-header/raster-table failure; this observation does not overturn that regression.

## Missing-table fallback: bounded proposals are feasible

TableFormer V1 runs only for layout clusters labeled table/document-index. No table cluster means no structure attempt. Changing accurate/fast mode cannot by itself recover a table omitted by the detector. [Table cluster gate](https://github.com/docling-project/docling/blob/24b03bbd75eedc45e1213310b076401fe5dd40dd/docling/models/stages/table_structure/table_structure_model.py#L248-L271).

The installed pdfplumber supports `page.find_tables(settings)` and `table.rows[*].cells`; cells are `(x0, top, x1, bottom)` or `None`. A general ruled-grid fallback can therefore retain real page/table/row/column coordinates without supplier-specific templates:

```python
for ti, table in enumerate(page.find_tables({
    "vertical_strategy": "lines", "horizontal_strategy": "lines"
})):
    for ri, row in enumerate(table.rows):
        for ci, bbox in enumerate(row.cells):
            physical_id = f"p{page.page_number}/grid/{ti}/r{ri}/c{ci}"
            # Preserve bbox/None; associate source words separately.
```

This is a proposal source, not proof every grid is a business table. Native vector rules do not exist in a raster table, and text-based table strategies depend on alignment. pdfplumber's own documentation says it works best on machine-generated PDFs. [Pinned documentation](https://github.com/jsvine/pdfplumber/blob/v0.11.11/README.md#extracting-tables), [row grouping source](https://github.com/jsvine/pdfplumber/blob/v0.11.11/pdfplumber/table.py).

For raster/headerless layouts, group retained OCR cells into geometric line bands and propose row continuations from repeated column alignment, retaining every contributing cell ID and bbox. This is an implementation inference, not an observed successful fallback. Bands are physical text lines, not automatically business rows: wrapped descriptions, stacked labels, merged cells, totals and side-by-side tables remain ambiguous. Preserve equal repeated rows separately; mark uncertain joins/splits and table coverage unresolved. A geometry fallback can restore candidate evidence while `payload` remains null; it cannot establish completeness merely because every proposed value has a source span.


### Merged text provenance correction

Installed `docling_core/transforms/serializer/doclang.py` slices multi-provenance text from `item.orig[start:end]`, explicitly not normalized `item.text`. The full-schema v2 adapter follows that contract for every text provenance. It validates integer bounds and source page membership, preserves original spans/provenance, and keeps invalid associations unresolved outside the evidence pool. This fixes the same-page label/value and cross-page duplication found during the interrupted v1 run.
