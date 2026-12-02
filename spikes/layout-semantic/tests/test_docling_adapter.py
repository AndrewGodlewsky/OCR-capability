import pytest

from spike2.parsers.docling import adapt


def exported():
    return {
        "pages": {"1": {"page_no": 1, "size": {"width": 100, "height": 200}}},
        "texts": [
            {
                "self_ref": "#/texts/0",
                "text": "Invoice TEST-1",
                "label": "text",
                "prov": [
                    {
                        "page_no": 1,
                        "bbox": {
                            "l": 10,
                            "t": 180,
                            "r": 90,
                            "b": 160,
                            "coord_origin": "BOTTOMLEFT",
                        },
                    }
                ],
            }
        ],
        "tables": [
            {
                "self_ref": "#/tables/0",
                "prov": [{"page_no": 1}],
                "data": {
                    "num_rows": 2,
                    "num_cols": 1,
                    "table_cells": [
                        {
                            "text": "AAA",
                            "start_row_offset_idx": i,
                            "end_row_offset_idx": i + 1,
                            "start_col_offset_idx": 0,
                            "end_col_offset_idx": 1,
                            "column_header": False,
                            "bbox": None,
                        }
                        for i in range(2)
                    ],
                },
            }
        ],
    }


def test_cell_identity_and_optional_geometry():
    result = adapt(exported(), "success", "a" * 64)
    cells = result["tables"][0]["cells"]
    assert len(cells) == 2
    assert cells[0]["id"] != cells[1]["id"]
    assert cells[0]["bbox"] is None
    assert result["elements"][0]["bbox"] == [0.1, 0.1, 0.9, 0.2]
    assert result["payload"] is None
    assert result["complete"] is False


def test_partial_conversion_never_reports_complete():
    result = adapt(exported(), "partial_success", "a" * 64)
    assert "partial_success" in result["issues"]
    assert all(page["coverage"] == "unverified" for page in result["pages"])


def test_unknown_coordinate_origin_rejected():
    data = exported()
    data["texts"][0]["prov"][0]["bbox"]["coord_origin"] = "guess"
    with pytest.raises(ValueError, match="origin"):
        adapt(data, "success", "a" * 64)


def test_missing_converted_pages_stay_in_ledger():
    from spike2.parsers.docling import retain_page_ledger

    record = adapt(exported(), "partial_success", "a" * 64)
    geometry = [{"page": i, "width": 100, "height": 200} for i in [1, 2]]
    retain_page_ledger(record, geometry)
    assert [p["id"] for p in record["pages"]] == [1, 2]
    assert record["pages"][1]["coverage"] == "failed"
    assert "missing_source_page" in record["issues"]
