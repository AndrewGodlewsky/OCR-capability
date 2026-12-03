from spike3.extraction import merge_chunks, select_rereads


def test_reread_correction_is_measured_but_disagreement_is_withheld(tmp_path):
    import json

    from spike3.document import canonical_words
    from spike3.extraction import extract_document

    image = tmp_path / "page.png"
    image.write_bytes(b"image")
    words = canonical_words(
        [
            {"text": "WRONG", "bbox": [0.1, 0.1, 0.2, 0.2]},
            {"text": "RIGHT", "bbox": [0.5, 0.5, 0.6, 0.6]},
        ]
    )
    document = {"pages": [{"number": 1, "image": str(image), "readers": {"native": words}}]}

    class FakeEngine:
        def __init__(self):
            self.values = iter([{"id": "WRONG"}, {"value": "RIGHT"}])

        def generate(self, *args):
            return {
                "seconds": 0,
                "response": {
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {"content": json.dumps(next(self.values))},
                        }
                    ]
                },
            }

    result = extract_document(
        document,
        {"type": "object", "additionalProperties": False, "properties": {"id": {"type": "string"}}},
        FakeEngine(),
        reread=True,
    )
    assert result["base"]["proposal_data"]["id"] == "WRONG"
    assert result["proposal_data"]["id"] == "RIGHT"
    assert result["data"]["id"] is None
    assert result["fields"]["/id"]["status"] == "reread_conflict"
    assert result["payload"] is None


def test_conflicting_scalars_stay_unresolved_and_identical_rows_are_not_deduplicated():
    schema = {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "items": {
                "type": "array",
                "items": {"type": "object", "properties": {"sku": {"type": "string"}}},
            },
        },
    }
    data, conflicts = merge_chunks(
        [{"id": "A", "items": [{"sku": "X"}]}, {"id": "B", "items": [{"sku": "X"}]}], schema
    )
    assert data == {"id": None, "items": [{"sku": "X"}, {"sku": "X"}]}
    assert conflicts == ["/id"]


def test_rereads_are_bounded_and_require_observable_source_location():
    fields = {
        f"/x{i}": {"value": "x", "status": "ambiguous", "evidence": [{"page": 1}], "features": {}}
        for i in range(12)
    }
    fields["/missing"] = {"value": None, "status": "missing", "evidence": [], "features": {}}
    selected = select_rereads(fields)
    assert len(selected) == 4
    assert "/missing" not in selected


def test_reread_does_not_guess_row_identity_from_an_array_index():
    fields = {
        "/items/1/sku": {
            "value": "X",
            "status": "ambiguous",
            "evidence": [{"page": 1}],
            "features": {"in_array": 1},
        }
    }
    assert select_rereads(fields) == []
