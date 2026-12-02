import pytest

from spike2.parsers.docling import adapt


def exported():
    return {
        "pages": {"1": {"page_no": 1, "size": {"width": 100, "height": 200}}},
        "texts": [
            {
                "self_ref": "#/texts/0",
                "text": "Invoice TEST-1",
                "orig": "Invoice TEST-1",
                "label": "text",
                "prov": [
                    {
                        "page_no": 1,
                        "charspan": [0, 14],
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


@pytest.mark.parametrize("second_page", [1, 2])
def test_merged_text_uses_original_fragment_for_each_provenance(second_page):
    data = exported()
    data["tables"] = []
    data["pages"]["2"] = {"size": {"width": 100, "height": 200}}
    item = data["texts"][0]
    item["orig"] = "Invoice\nTEST-1"
    item["text"] = "Invoice TEST-1 normalized"
    first = dict(item["prov"][0], charspan=[0, 7])
    second = dict(first, page_no=second_page, charspan=[8, 14])
    item["prov"] = [first, second]
    record = adapt(data, "success", "a" * 64)
    assert [e["text"] for e in record["elements"]] == ["Invoice", "TEST-1"]
    assert [e["source_charspan"] for e in record["elements"]] == [[0, 7], [8, 14]]
    assert record["elements"][1]["source_provenance"] == second
    if second_page == 2:
        assert record["pages"][0]["text"] == "Invoice\n"
        assert record["pages"][1]["text"] == "TEST-1\n"


@pytest.mark.parametrize(
    "span", [None, [], [0], [0, 99], [-1, 4], [5, 2], [0, 0], [0, 2.5], [False, 3]]
)
def test_invalid_text_provenance_is_retained_but_not_used_as_evidence(span):
    data = exported()
    data["tables"] = []
    data["texts"][0]["prov"][0]["charspan"] = span
    record = adapt(data, "success", "a" * 64)
    assert record["elements"] == []
    assert record["pages"][0]["text"] == ""
    assert "text_provenance_unresolved" in record["issues"]
    assert record["unresolved_texts"][0]["item"] == data["texts"][0]


@pytest.mark.parametrize("missing", ["orig", "prov"])
def test_missing_original_or_provenance_cannot_create_source_evidence(missing):
    data = exported()
    data["tables"] = []
    del data["texts"][0][missing]
    record = adapt(data, "success", "a" * 64)
    assert record["elements"] == []
    assert "text_provenance_unresolved" in record["issues"]
