import json

from spike2.extraction import extract


def fixture():
    elements = [dict(id="header", page=1, start=0, text="Invoice AB-42", end=13)]
    cells = []
    for row in range(2):
        for col, text in enumerate(["Bracket", "2"]):
            cell = dict(
                id=f"c{row}{col}",
                page=1,
                start=14 + row * 10 + col * 8,
                text=text,
                row_start=row,
                row_end=row + 1,
                col_start=col,
                col_end=col + 1,
            )
            elements.append(cell)
            cells.append(cell)
    return dict(
        pages=[dict(id=1, text="Invoice AB-42\nBracket\n2\nBracket\n2\n")],
        elements=elements,
        tables=[dict(id="t", provenance=[dict(page_no=1)], cells=cells)],
    )


SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "invoice": {
            "type": "object",
            "additionalProperties": False,
            "properties": {"id": {"type": "string"}},
        },
        "items": {
            "type": "array",
            "maxItems": 100,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {"name": {"type": "string"}, "quantity": {"type": "integer"}},
            },
        },
    },
}


def response(value, **metadata):
    return dict(content=json.dumps(value), stop_type="eos", truncated=False, **metadata)


def test_full_nested_typed_candidates_and_duplicate_rows_keep_order():
    replies = iter(
        [
            response({"invoice": {"id": {"value": "AB-42", "source_id": "header"}}}),
            response(
                {
                    "rows": [
                        {
                            "source_row_id": f"t/r{r}",
                            "values": {
                                "name": {"value": "Bracket", "source_id": f"c{r}0"},
                                "quantity": {"value": "2", "source_id": f"c{r}1"},
                            },
                        }
                        for r in [1, 0]
                    ]
                }
            ),
        ]
    )
    result = extract(SCHEMA, fixture(), lambda _: next(replies), lambda _: 100)
    assert result["data"] == {
        "invoice": {"id": "AB-42"},
        "items": [{"name": "Bracket", "quantity": 2}, {"name": "Bracket", "quantity": 2}],
    }
    assert result["row_sources"]["/items"] == ["t/r0", "t/r1"]
    assert result["fields"]["/items/0/quantity"]["evidence"]["source_id"] == "c01"
    assert result["payload"] is None and not result["complete"]


def test_truncated_output_is_retained_but_never_projected():
    def generate(_):
        return dict(
            content='{"invoice":{"id":{"value":"AB-42","source_id":"header"}}}',
            stop_type="limit",
            truncated=False,
        )

    result = extract(SCHEMA, fixture(), generate, lambda _: 100)
    assert result["data"]["invoice"]["id"] is None
    assert "output_incomplete" in result["issues"]
    assert result["calls"][0]["response"]["content"]


def test_missing_rows_and_unknown_ids_are_not_complete():
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"items": SCHEMA["properties"]["items"]},
    }
    result = extract(
        schema,
        fixture(),
        lambda _: response(
            {"rows": [{"source_row_id": "invented", "values": {"name": {"value": "Bracket"}}}]}
        ),
        lambda _: 100,
    )
    assert result["data"]["items"] is None
    assert "unknown_row_id" in result["issues"]
    assert result["row_coverage"]["/items"]["unreturned"] == ["t/r0", "t/r1"]


def test_conflicting_pages_hold_scalar_and_keep_alternatives():
    document = fixture()
    document["pages"].append(dict(id=2, text="AB-43"))
    document["elements"].append(dict(id="second", page=2, start=0, text="AB-43"))
    replies = iter(
        [
            response({"id": {"value": "AB-42", "source_id": "header"}}),
            response({"id": {"value": "AB-43", "source_id": "second"}}),
        ]
    )
    result = extract(
        {"type": "object", "additionalProperties": False, "properties": {"id": {"type": "string"}}},
        document,
        lambda _: next(replies),
        lambda _: 100,
    )
    assert result["data"]["id"] is None
    assert result["fields"]["/id"]["status"] == "conflict"
    assert len(result["fields"]["/id"]["alternatives"]) == 2


def test_call_limit_and_indivisible_oversize_are_explicit():
    document = fixture()
    document["pages"] = [dict(id=i, text="x") for i in range(1, 19)]
    document["elements"] = [dict(id=f"e{i}", page=i, start=0, text="x") for i in range(1, 19)]
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"id": {"type": "string"}},
    }
    result = extract(schema, document, lambda _: response({"id": None}), lambda _: 100)
    assert len(result["calls"]) == 16
    assert "call_budget_exceeded" in result["issues"]
    result = extract(
        schema, fixture(), lambda _: (_ for _ in ()).throw(AssertionError()), lambda _: 7000
    )
    assert not result["calls"] and "indivisible_input_over_budget" in result["issues"]


def test_raw_proposal_scoring_is_separate_from_grounded_projection():
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"id": {"type": "string"}},
    }
    result = extract(
        schema,
        fixture(),
        lambda _: response({"id": {"value": "HALLUCINATION", "source_id": "header"}}),
        lambda _: 100,
    )
    assert result["data"] == {"id": None}
    assert result["proposal_data"] == {"id": "HALLUCINATION"}


def test_one_source_span_cannot_silently_fill_two_business_roles():
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"seller": {"type": "string"}, "buyer": {"type": "string"}},
    }
    value = {"value": "AB-42", "source_id": "header"}
    result = extract(
        schema, fixture(), lambda _: response({"seller": value, "buyer": value}), lambda _: 100
    )
    assert result["data"] == {"seller": None, "buyer": None}
    assert "shared_source_roles" in result["issues"]


def test_fixed_key_row_response_is_projected():
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"items": SCHEMA["properties"]["items"]},
    }
    result = extract(
        schema,
        fixture(),
        lambda _: response(
            {
                "rows": {
                    "t/r1": {
                        "name": {"value": "Bracket", "source_id": "c10"},
                        "quantity": {"value": "2", "source_id": "c11"},
                    },
                    "t/r0": None,
                }
            }
        ),
        lambda _: 100,
    )
    assert result["data"]["items"] == [{"name": "Bracket", "quantity": 2}]
    assert result["row_coverage"]["/items"]["unreturned"] == ["t/r0"]
    assert result["pages"][0]["status"] == "attempted_unverified"


def test_unknown_model_rows_are_counted_even_when_typed_projection_excludes_them():
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"items": SCHEMA["properties"]["items"]},
    }
    result = extract(
        schema,
        fixture(),
        lambda _: response({"rows": {"invented": {"name": {"value": "Wrong"}}}}),
        lambda _: 100,
    )
    assert result["proposal_rejections"]["unknown_rows"] == 1


def test_overlapping_source_spans_are_not_independent_business_roles():
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {"seller": {"type": "string"}, "buyer": {"type": "string"}},
    }
    document = fixture()
    document["elements"][0]["text"] = "Acme Ltd"
    result = extract(
        schema,
        document,
        lambda _: response(
            {
                "seller": {"value": "Acme Ltd", "source_id": "header"},
                "buyer": {"value": "Acme", "source_id": "header"},
            }
        ),
        lambda _: 100,
    )
    assert result["data"] == {"seller": None, "buyer": None}
