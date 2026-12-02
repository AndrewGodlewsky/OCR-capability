import pytest

from spike2.engine import check_budget


@pytest.mark.parametrize("count", [6145, 8192, -1, True, None])
def test_input_overflow_or_unknown_count_refused(count):
    with pytest.raises(ValueError):
        check_budget(count)


def test_budget_reserves_all_output_tokens():
    assert check_budget(6144) == 2048
