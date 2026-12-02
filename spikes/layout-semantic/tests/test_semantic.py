import json

import pytest

from spike2 import semantic


def schema():
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {"reference": {"type": "string", "description": "Invoice identifier"}},
        "required": ["reference"],
    }


def test_template_keeps_dynamic_name_and_description():
    prompt = semantic.prompt_for(schema(), "Invoice number: INV-25")
    assert '"reference": "verbatim-string"' in prompt
    assert "Invoice identifier" in prompt
    assert prompt.endswith("<|im_start|>assistant\n")
    assert "# Context:\n" in prompt


def test_field_definitions_are_not_offered_as_source_facts():
    prompt = semantic.prompt_for(schema(), "Invoice number: INV-25")
    context = prompt.split("# Context:\n", 1)[1].split("<|im_end|>", 1)[0]
    assert context == "Invoice number: INV-25"
    assert "Invoice identifier" in prompt.split("# Context:\n", 1)[0]


@pytest.mark.parametrize(
    "bad",
    [
        {"$ref": "https://example.org/schema"},
        {"type": "object", "additionalProperties": True, "properties": {}},
    ],
)
def test_unadmitted_schema_rejected(bad):
    with pytest.raises(ValueError):
        semantic.prompt_for(bad, "text")


def test_model_limit_does_not_turn_prefix_into_success():
    result = semantic.interpret(
        {"content": '{"reference":"INV-25"}', "stop_type": "limit", "truncated": False},
        schema(),
        "Invoice number: INV-25",
    )
    assert result["payload"] is None
    assert result["data"]["reference"] is None
    assert "generation_incomplete" in result["issues"]


@pytest.mark.parametrize("content", ['{"reference":', '{"reference":"INV-25","extra":3}'])
def test_malformed_or_extra_output_is_unverified(content):
    result = semantic.interpret(
        {"content": content, "stop_type": "eos", "truncated": False}, schema(), "INV-25"
    )
    assert result["data"]["reference"] is None
    assert result["issues"]


def test_unknown_and_repeated_evidence_never_invents_offsets():
    for text, value in [("INV-25 INV-25", "INV-25"), ("Invoice INV-25", "INV-30")]:
        result = semantic.interpret(
            {"content": json.dumps({"reference": value}), "stop_type": "eos", "truncated": False},
            schema(),
            text,
        )
        assert result["data"]["reference"] is None
        assert result["fields"]["/reference"]["probability_correct"] is None
        assert result["fields"]["/reference"]["alternatives"] == [value]


def test_unique_verbatim_proposal_keeps_source_span_and_unknown_confidence():
    result = semantic.interpret(
        {"content": '{"reference":"INV-25"}', "stop_type": "eos", "truncated": False},
        schema(),
        "Invoice INV-25",
    )
    field = result["fields"]["/reference"]
    assert result["data"] == {"reference": "INV-25"}
    assert field["evidence"] == {"start": 8, "end": 14, "text": "INV-25"}
    assert field["probability_correct"] is None
    assert result["payload"] is None
    assert result["complete"] is False


@pytest.mark.parametrize("format", ["date", "date-time"])
def test_invalid_formatted_string_is_not_projected(format):
    request = schema()
    request["properties"]["reference"]["format"] = format
    result = semantic.interpret(
        {"content": '{"reference":"not-a-date"}', "stop_type": "eos", "truncated": False},
        request,
        "not-a-date",
    )
    assert result["data"]["reference"] is None
    assert result["schema_valid"] is False


@pytest.mark.parametrize(
    "content",
    [
        '{"reference":"INV-25","reference":"INV-30"}',
        '{"reference":NaN}',
        '{"reference":Infinity}',
    ],
)
def test_invalid_json_values_or_duplicate_keys_do_not_hide_conflicts(content):
    result = semantic.interpret(
        {"content": content, "stop_type": "eos", "truncated": False}, schema(), "INV-25 INV-30"
    )
    assert result["data"]["reference"] is None
    assert "malformed_or_extra_model_output" in result["issues"]
    json.dumps(result, allow_nan=False)


def test_shared_source_span_remains_ambiguous_between_fields():
    request = schema()
    request["properties"]["other"] = {"type": "string"}
    result = semantic.interpret(
        {
            "content": '{"reference":"INV-25","other":"INV-25"}',
            "stop_type": "eos",
            "truncated": False,
        },
        request,
        "INV-25",
    )
    assert result["data"] == {"reference": None, "other": None}
    assert "shared_source_span" in result["issues"]
