from spike2.tables import physical_rows


def table(page=1):
    return {
        "id": f"t{page}",
        "provenance": [{"page_no": page}],
        "num_rows": 3,
        "num_cols": 2,
        "cells": [
            {
                "id": f"p{page}.r{r}.c{c}",
                "page": page,
                "row_start": r,
                "row_end": r + 1,
                "col_start": c,
                "col_end": c + 1,
                "column_header": r == 0,
                "text": [
                    ["SKU", "Description"],
                    ["AAA", "Steel\nBracket"],
                    ["AAA", "Steel\nBracket"],
                ][r][c],
            }
            for r in range(3)
            for c in range(2)
        ],
    }


def test_repeated_equal_rows_stay_distinct_and_wrapped_cells_stay_one_cell():
    rows, issues = physical_rows({"tables": [table()]})
    assert len(rows) == 2
    assert [r["id"] for r in rows] == ["t1/r1", "t1/r2"]
    assert rows[0]["cells"][1]["text"] == "Steel Bracket"
    assert rows[0]["cells"][1]["id"] == "p1.r1.c1"
    assert rows[0]["cells"][1]["header"] == "Description"
    assert not issues


def test_repeated_headers_and_pages_do_not_merge_identical_skus():
    rows, issues = physical_rows({"tables": [table(1), table(2)]})
    assert len(rows) == 4
    assert len({r["id"] for r in rows}) == 4


def test_spanning_rows_and_missing_geometry_remain_explicit():
    source = table()
    source["cells"][2]["row_end"] = 3
    rows, issues = physical_rows({"tables": [source]})
    assert "spanning_or_inconsistent_rows" in issues
    assert len(rows) == 2


def test_unassigned_multipage_cells_not_given_invented_page():
    source = table()
    source["provenance"].append({"page_no": 2})
    rows, issues = physical_rows({"tables": [source]})
    assert rows == []
    assert "ambiguous_table_page" in issues


def test_exact_requested_column_header_disambiguates_equal_row_numbers():
    from spike2.tables import field_sources

    row = {"cells": [{"id": "a", "header": "Description"}, {"id": "b", "header": "Quantity"}]}
    sources = [{"id": "a", "text": "Type 2"}, {"id": "b", "text": "2"}]
    assert field_sources({"path": "/custom", "spec": {"title": "Quantity"}}, row, sources) == [
        sources[1]
    ]
