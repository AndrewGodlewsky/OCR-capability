from spike3.document import canonical_words
from spike3.verification import typed_data, verify_fields


def document(words):
    return {
        "pages": [
            {
                "number": 1,
                "readers": {
                    "native": canonical_words(
                        [
                            {"text": word, "bbox": [i / 20, 0.1, (i + 1) / 20, 0.2]}
                            for i, word in enumerate(words)
                        ]
                    )
                },
            }
        ]
    }


def test_unique_evidence_matches_original_text_and_ambiguous_is_withheld():
    schema = {"type": "object", "properties": {"id": {"type": "string"}}}
    grounded, fields = verify_fields({"id": "ABC"}, schema, document(["Invoice", "ABC"]))
    assert grounded == {"id": "ABC"}
    assert fields["/id"]["evidence"][0]["text"] == "ABC"
    assert fields["/id"]["probability"] is None
    grounded, fields = verify_fields({"id": "ABC"}, schema, document(["ABC", "ABC"]))
    assert grounded == {"id": None}
    assert fields["/id"]["status"] == "ambiguous"


def test_numeric_match_cannot_use_a_fragment_of_identifier():
    schema = {"type": "object", "properties": {"amount": {"type": "number"}}}
    grounded, _ = verify_fields({"amount": 123}, schema, document(["INV-123"]))
    assert grounded == {"amount": None}


def test_original_constraints_and_missing_values_are_preserved():
    schema = {
        "type": "object",
        "properties": {
            "amount": {"type": "number", "minimum": 0},
            "id": {"type": "string", "default": "invented"},
        },
    }
    data, rejected = typed_data({"amount": -3}, schema)
    assert data == {"amount": None, "id": None}
    assert "/amount" in rejected


def test_repeated_equal_rows_preserve_order_and_distinct_occurrences():
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {"type": "object", "properties": {"sku": {"type": "string"}}},
            }
        },
    }
    candidate = {"items": [{"sku": "A"}, {"sku": "A"}]}
    data, _ = typed_data(candidate, schema)
    assert data == candidate
    grounded, fields = verify_fields(data, schema, document(["A", "A"]))
    assert len(grounded["items"]) == 2
    # Ambiguous physical association is not resolved merely by equal row counts.
    assert fields["/items/0/sku"]["status"] == "ambiguous"


def test_full_schema_validation_reports_required_and_array_constraints():
    from spike3.verification import schema_issues

    schema = {
        "type": "object",
        "required": ["id"],
        "properties": {
            "id": {"type": "string"},
            "rows": {"type": "array", "minItems": 2, "maxItems": 2},
        },
    }
    issues = schema_issues({"rows": [1]}, schema)
    assert {i["keyword"] for i in issues} == {"required", "minItems"}


def test_admitted_201_row_array_is_not_silently_discarded():
    from spike3.contract import prepare
    from spike3.verification import typed_data

    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "rows": {
                "type": "array",
                "maxItems": 1000,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {"id": {"type": "integer"}},
                },
            }
        },
    }
    prepare(schema)
    value = {"rows": [{"id": i} for i in range(201)]}
    assert typed_data(value, schema) == (value, [])
