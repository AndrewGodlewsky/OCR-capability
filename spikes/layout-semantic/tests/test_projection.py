import pytest

from spike2.projection import resolve, strict_json


def element(text, identifier="p1.e0", start=0):
    return {
        "id": identifier,
        "text": text,
        "page": 1,
        "start": start,
        "end": start + len(text),
        "bbox": None,
    }


def test_numeric_value_is_normalized_from_actual_source_not_generated_arithmetic():
    item = element("Amount: $1,250.50")
    result = resolve({"value": "1,250.50", "source_id": item["id"]}, {"type": "number"}, [item])
    assert result["value"] == 1250.5
    assert result["evidence"]["text"] == "1,250.50"
    assert result["evidence"]["start"] == 9
    assert (
        resolve({"value": "1250.51", "source_id": item["id"]}, {"type": "number"}, [item])["value"]
        is None
    )


def test_repeated_amounts_can_be_scoped_to_actual_cell_but_not_first_global_match():
    sources = [element("42.00", "seller", 0), element("42.00", "buyer", 6)]
    assert (
        resolve({"value": "42.00", "source_id": "buyer"}, {"type": "number"}, sources)["evidence"][
            "start"
        ]
        == 6
    )
    assert (
        resolve({"value": "42.00", "source_id": None}, {"type": "number"}, sources)["value"] is None
    )
    assert (
        resolve({"value": "42.00", "source_id": "invented"}, {"type": "number"}, sources)["value"]
        is None
    )


def test_whitespace_join_preserves_original_span():
    raw = "Steel\n  Bracket"
    value = resolve(
        {"value": "Steel Bracket", "source_id": "p1.e0"}, {"type": "string"}, [element(raw)]
    )
    assert value["value"] == "Steel Bracket"
    assert value["evidence"]["text"] == raw
    assert value["evidence"]["end"] == len(raw)


@pytest.mark.parametrize(
    "spec,value,raw",
    [
        ({"type": "integer"}, "2.5", "2.5"),
        ({"type": "number"}, "10000000000000001", "10000000000000001"),
        ({"type": "boolean"}, "true", "Commercial: [ ] Residential: [X]"),
        ({"type": "string", "format": "date"}, "yesterday", "yesterday"),
    ],
)
def test_unsupported_or_invented_normalization_does_not_fill(spec, value, raw):
    assert resolve({"value": value, "source_id": "p1.e0"}, spec, [element(raw)])["value"] is None


def test_literal_boolean_has_evidence():
    result = resolve(
        {"value": "yes", "source_id": "p1.e0"}, {"type": "boolean"}, [element("Commercial: yes")]
    )
    assert result["value"] is True
    assert result["evidence"]["text"] == "yes"


@pytest.mark.parametrize(
    "raw", ['{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', "```json\n{}\n```"]
)
def test_malformed_model_json_is_not_repaired(raw):
    with pytest.raises(ValueError):
        strict_json(raw)


def test_blank_proposal_is_missing():
    from spike2.projection import resolve

    assert (
        resolve({"value": "  \n ", "source_id": "x"}, {"type": "string"}, [])["status"] == "missing"
    )


def test_numeric_tokens_do_not_start_inside_hyphenated_identifiers():
    from spike2.projection import resolve

    source = {"id": "x", "page": 1, "start": 0, "text": "A-02"}
    assert resolve({"value": "2"}, {"type": "integer"}, [source])["value"] is None
