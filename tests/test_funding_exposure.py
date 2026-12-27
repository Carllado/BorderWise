"""Historical funding exposure validation."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from engine.funding_exposure import (
    historical_funding_frame,
    analyze_funding_exposure,
)


def indicator(values=(30.71, 28.88, 33.21, 33.14)):
    start = date(2023, 1, 3)

    return SimpleNamespace(
        currency="TWD",
        history=tuple(
            (start + timedelta(days=i), value)
            for i, value in enumerate(values)
        ),
    )


@pytest.fixture
def result():
    return analyze_funding_exposure(
        indicator(),
        27000,
        1000000,
        0.5,
        500,
    )


@pytest.mark.parametrize(
    "field,expected",
    [
        ("initial_rate", 30.71),
        ("latest_rate", 33.14),
        ("initial_cost", 833815.85),
        ("latest_cost", 899753.90),
        ("minimum_cost", 784158.80),
        ("maximum_cost", 901653.35),
        ("additional_cost", 65938.05),
        ("base_cost", 894780.00),
        ("markup_cost", 4473.90),
        ("total_fees", 4973.90),
        ("observations", 4),
    ],
)
def test_reference_results(result, field, expected):
    assert result[field] == pytest.approx(expected)


def test_change_percentage(result):
    assert result["change_pct"] == pytest.approx(
        (899753.90 / 833815.85 - 1) * 100
    )


def test_average_cost(result):
    expected = sum(
        rate * 27000 * 1.005 + 500
        for rate in (30.71, 28.88, 33.21, 33.14)
    ) / 4

    assert result["average_cost"] == pytest.approx(
        expected
    )


def test_remaining_savings(result):
    assert result["resilience"]["buffer"] == (
        pytest.approx(100246.10)
    )


def test_funded_status(result):
    assert result["resilience"]["status"] == "FUNDED"


def test_shortfall_status():
    result = analyze_funding_exposure(
        indicator(), 27000, 800000, 0.5, 500
    )

    assert result["resilience"]["status"] == "SHORTFALL"
    assert result["resilience"]["shortfall"] == (
        pytest.approx(99753.90)
    )


def test_break_even_rate(result):
    assert result["break_even_rate"] == pytest.approx(
        999500 / (27000 * 1.005)
    )


def test_fx_headroom(result):
    assert result["fx_headroom_pct"] == pytest.approx(
        (result["break_even_rate"] / 33.14 - 1) * 100
    )


def test_insufficient_fixed_fee():
    result = analyze_funding_exposure(
        indicator(), 27000, 100, 0.5, 500
    )

    assert result["break_even_rate"] == 0


def test_zero_savings():
    result = analyze_funding_exposure(
        indicator(), 27000, 0
    )

    assert result["resilience"]["coverage_pct"] == 0


def test_exact_funding():
    result = analyze_funding_exposure(
        indicator(), 27000, 894780
    )

    assert result["resilience"]["buffer"] == (
        pytest.approx(0)
    )

    assert result["resilience"]["status"] == "FUNDED"


def test_no_transfer_fees():
    result = analyze_funding_exposure(
        indicator(), 27000, 1000000
    )

    assert result["latest_cost"] == pytest.approx(
        894780
    )

    assert result["total_fees"] == 0


def test_scenario_count(result):
    assert len(result["scenarios"]) == 7


def test_zero_shock(result):
    baseline = next(
        row for row in result["scenarios"]
        if row["shock_pct"] == 0
    )

    assert baseline["total_cost"] == pytest.approx(
        result["latest_cost"]
    )

    assert baseline["additional_cost"] == 0


def test_positive_shock(result):
    scenario = next(
        row for row in result["scenarios"]
        if row["shock_pct"] == 10
    )

    assert scenario["total_cost"] == pytest.approx(
        989679.29
    )


def test_negative_shock(result):
    scenario = next(
        row for row in result["scenarios"]
        if row["shock_pct"] == -10
    )

    assert scenario["total_cost"] == pytest.approx(
        809828.51
    )


def test_custom_shocks():
    result = analyze_funding_exposure(
        indicator(),
        27000,
        1000000,
        shocks=[0, 25],
    )

    assert len(result["scenarios"]) == 2


def test_empty_history():
    assert analyze_funding_exposure(
        indicator([]), 27000, 1000000
    ) is None


def test_single_observation():
    result = analyze_funding_exposure(
        indicator([32]), 27000, 1000000
    )

    assert result["change_pct"] == 0
    assert result["minimum_cost"] == result["maximum_cost"]


def test_favorable_historical_change():
    result = analyze_funding_exposure(
        indicator([34, 32]), 27000, 1000000
    )

    assert result["additional_cost"] < 0
    assert result["change_pct"] < 0


def test_history_columns(result):
    assert list(result["history"].columns) == [
        "date",
        "exchange_rate",
        "base_cost",
        "markup_cost",
        "fixed_fee",
        "total_fees",
        "total_cost",
    ]


def test_history_length(result):
    assert len(result["history"]) == 4


def test_original_indicator_unchanged():
    item = indicator()
    original = item.history

    historical_funding_frame(item, 27000, 0.5, 500)

    assert item.history == original


@pytest.mark.parametrize(
    "amount,savings,markup,fee",
    [
        (0, 1000, 0, 0),
        (-1, 1000, 0, 0),
        (1000, -1, 0, 0),
        (1000, 1000, -1, 0),
        (1000, 1000, 0, -1),
        (float("nan"), 1000, 0, 0),
        (float("inf"), 1000, 0, 0),
        (1000, float("inf"), 0, 0),
        (1000, 1000, float("nan"), 0),
        (1000, 1000, 0, float("inf")),
    ],
)
def test_invalid_inputs(amount, savings, markup, fee):
    with pytest.raises(ValueError):
        analyze_funding_exposure(
            indicator(),
            amount,
            savings,
            markup,
            fee,
        )


@pytest.mark.parametrize(
    "rate",
    [0, -1, float("nan"), float("inf")],
)
def test_invalid_exchange_rate(rate):
    with pytest.raises(ValueError):
        historical_funding_frame(
            indicator([rate]), 27000
        )


def test_numeric_overflow():
    with pytest.raises(ValueError):
        historical_funding_frame(
            indicator([1e308]), 1e308
        )
