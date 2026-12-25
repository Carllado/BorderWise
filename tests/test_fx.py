import pytest

from engine.fx import (
    convert_currency,
    transfer_cost,
    stressed_rate,
    break_even_rate,
    funding_resilience,
    sensitivity_analysis
)


def test_twd_conversion():
    assert convert_currency(27000, 32) == 864000


def test_jpy_conversion():
    assert convert_currency(27000, 150) == 4050000


def test_zero_amount():
    assert convert_currency(0, 32) == 0


def test_transfer_without_fees():
    result = transfer_cost(27000, 32)
    assert result.total_cost == 864000


def test_transfer_with_fees():
    result = transfer_cost(81000, 32, 0.5, 500)

    assert result.base_cost == 2592000
    assert result.markup_cost == 12960
    assert result.total_fees == 13460
    assert result.total_cost == 2605460
    assert result.effective_rate == pytest.approx(32.16)


def test_positive_fx_shock():
    assert stressed_rate(32, 5) == pytest.approx(33.6)


def test_negative_fx_shock():
    assert stressed_rate(32, -10) == pytest.approx(28.8)


def test_break_even_rate():
    rate = break_even_rate(2700000, 81000, 0.5, 500)

    result = transfer_cost(81000, rate, 0.5, 500)

    assert result.total_cost == pytest.approx(2700000)


def test_break_even_insufficient_fee_funding():
    assert break_even_rate(100, 1000, 0.5, 500) == 0


def test_positive_buffer():
    result = funding_resilience(2700000, 2605460)

    assert result["buffer"] == 94540
    assert result["shortfall"] == 0
    assert result["status"] == "FUNDED"


def test_negative_buffer():
    result = funding_resilience(2700000, 2735708)

    assert result["buffer"] == -35708
    assert result["shortfall"] == 35708
    assert result["status"] == "SHORTFALL"


def test_exact_funding():
    result = funding_resilience(1000, 1000)

    assert result["buffer"] == 0
    assert result["status"] == "FUNDED"


def test_zero_obligations():
    result = funding_resilience(1000, 0)

    assert result["coverage_pct"] is None
    assert result["surplus"] == 1000


def test_sensitivity_analysis():
    results = sensitivity_analysis(
        81000, 32, 2700000, 0.5, 500
    )

    assert len(results) == 7

    assert results[2]["total_cost"] == pytest.approx(
        2605460
    )

    assert results[3]["shortfall"] == pytest.approx(
        35708
    )

    assert results[4]["shortfall"] == pytest.approx(
        165956
    )


def test_sensitivity_monotonicity():
    results = sensitivity_analysis(
        81000, 32, 2700000, 0.5, 500
    )

    costs = [row["total_cost"] for row in results]

    assert costs == sorted(costs)


@pytest.mark.parametrize("rate", [0, -1, float("nan"), float("inf")])
def test_invalid_exchange_rate(rate):
    with pytest.raises(ValueError):
        convert_currency(1000, rate)


def test_negative_amount():
    with pytest.raises(ValueError):
        convert_currency(-1000, 32)


def test_negative_markup():
    with pytest.raises(ValueError):
        transfer_cost(1000, 32, -1)


def test_negative_fee():
    with pytest.raises(ValueError):
        transfer_cost(1000, 32, 0.5, -500)


def test_impossible_currency_shock():
    with pytest.raises(ValueError):
        stressed_rate(32, -100)


def test_invalid_funding():
    with pytest.raises(ValueError):
        funding_resilience(-1000, 500)


def test_zero_break_even_obligation():
    with pytest.raises(ValueError):
        break_even_rate(1000, 0)
