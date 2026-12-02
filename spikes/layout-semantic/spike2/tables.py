"""Retain physical source row identity; never deduplicate by content or SKU."""

import re


def field_sources(field, row, sources):
    """An exact caller label/header match narrows evidence; no fuzzy role inference."""

    def key(text):
        return re.sub(r"[^a-z0-9]", "", str(text).lower())

    labels = {key(field["path"].split("/")[-1]), key(field["spec"].get("title", ""))}
    labels.update(key(label) for label in field["spec"].get("x-labels", []))
    labels.discard("")
    matched = {cell["id"] for cell in row["cells"] if key(cell["header"]) in labels}
    return [s for s in sources if s["id"] in matched] if matched else sources


def physical_rows(document):
    rows, issues = [], []
    for table in document["tables"]:
        provenance = table["provenance"]
        if len(provenance) != 1:
            issues.append("ambiguous_table_page")
            continue
        page = provenance[0]["page_no"]
        headers = {}
        groups = {}
        for cell in table["cells"]:
            if cell["row_end"] != cell["row_start"] + 1:
                issues.append("spanning_or_inconsistent_rows")
            groups.setdefault(cell["row_start"], []).append(cell)
        for index, cells in sorted(groups.items()):
            cells = sorted(cells, key=lambda c: c["col_start"])
            if all(c.get("column_header") or not c["text"].strip() for c in cells):
                for cell in cells:
                    for column in range(cell["col_start"], cell["col_end"]):
                        headers[column] = " ".join(cell["text"].split())
                continue
            rows.append(
                {
                    "id": f"{table['id']}/r{index}",
                    "table_id": table["id"],
                    "page": page,
                    "index": index,
                    "cells": [
                        {
                            "id": c["id"],
                            "text": " ".join(c["text"].split()),
                            "header": headers.get(c["col_start"], ""),
                            "column": c["col_start"],
                        }
                        for c in cells
                    ],
                }
            )
    # Stable page sort preserves Docling's table sequence, including indices greater than nine.
    return sorted(rows, key=lambda row: row["page"]), sorted(set(issues))
