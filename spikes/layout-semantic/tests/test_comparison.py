from spike2.comparison import score


def test_null_is_abstention_not_a_prediction_and_failure_stays_in_denominator():
    truth = {"id": "A", "amount": 2}
    result = score(truth, {"id": None, "amount": 3}, {"status": "review_required"})
    assert (
        result["expected_fields"],
        result["returned_fields"],
        result["missing_fields"],
        result["wrong_fields"],
    ) == (2, 1, 1, 1)
    failed = score(truth, {}, {"status": "timeout"})
    assert failed["expected_fields"] == failed["missing_fields"] == 2
    assert failed["correct_fields"] == 0


def test_row_order_and_duplicates_are_strict_and_extra_fields_cost_precision():
    truth = {"items": [{"sku": "A"}, {"sku": "A"}, {"sku": "B"}]}
    actual = {"items": [{"sku": "A"}, {"sku": "B"}], "invented": "x"}
    result = score(truth, actual, {})
    assert result["correct_fields"] == 1
    assert result["returned_fields"] == 3
    assert result["tables"]["/items"]["correct_ordered_rows"] == 1
    assert not result["candidate_exact"]


def test_booleans_are_not_numbers_and_nested_missing_is_counted():
    result = score(
        {"nested": {"qty": 1, "flag": True}}, {"nested": {"qty": True, "flag": None}}, {}
    )
    assert result["wrong_fields"] == 1 and result["missing_fields"] == 1
