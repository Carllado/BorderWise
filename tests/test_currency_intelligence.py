"""Currency Intelligence quantitative validation."""

from datetime import date, timedelta
from types import SimpleNamespace

import math
import pytest

from ui.currency_intelligence import (
    currency_summary,
    format_percent,
    historical_volatility,
)

from engine.market_chart_data import fx_rate_frame


def make_indicator(values, rolling=()):
    start = date(2026, 1, 1)

    return SimpleNamespace(
        currency="TWD",
        history=tuple(
            (start + timedelta(days=i), value)
            for i, value in enumerate(values)
        ),
        rolling_volatility_history=rolling,
    )


@pytest.fixture
def indicator():
    return make_indicator([32.0, 33.0, 34.0])


def test_initial_rate(indicator):
    assert currency_summary(indicator)["initial"] == 32


def test_latest_rate(indicator):
    assert currency_summary(indicator)["latest"] == 34


def test_minimum(indicator):
    assert currency_summary(indicator)["minimum"] == 32


def test_maximum(indicator):
    assert currency_summary(indicator)["maximum"] == 34


def test_mean(indicator):
    assert currency_summary(indicator)["mean"] == 33


def test_fx_change(indicator):
    assert currency_summary(indicator)["change_pct"] == (
        pytest.approx(6.25)
    )


def test_inverse_currency_change(indicator):
    assert currency_summary(indicator)[
        "currency_value_change_pct"
    ] == pytest.approx((32 / 34 - 1) * 100)


def test_negative_fx_change():
    indicator = make_indicator([34, 33, 32])

    assert currency_summary(indicator)["change_pct"] < 0


def test_flat_fx_change():
    indicator = make_indicator([32, 32, 32])

    assert currency_summary(indicator)["change_pct"] == 0


def test_observation_count(indicator):
    assert currency_summary(indicator)["observations"] == 3


def test_first_date(indicator):
    assert currency_summary(indicator)["first_date"] == (
        date(2026, 1, 1)
    )


def test_latest_date(indicator):
    assert currency_summary(indicator)["latest_date"] == (
        date(2026, 1, 3)
    )


def test_empty_history():
    assert currency_summary(make_indicator([])) is None


def test_single_observation():
    summary = currency_summary(make_indicator([32]))

    assert summary["change_pct"] == 0
    assert summary["volatility_pct"] is None


def test_two_observations():
    summary = currency_summary(make_indicator([32, 33]))

    assert summary["volatility_pct"] is None


def test_constant_rate_volatility():
    indicator = make_indicator([32, 32, 32, 32])

    assert currency_summary(indicator)[
        "volatility_pct"
    ] == pytest.approx(0)


def test_annualized_volatility(indicator):
    r1 = math.log(33 / 32)
    r2 = math.log(34 / 33)

    expected = (
        abs(r1 - r2)
        / math.sqrt(2)
        * math.sqrt(252)
        * 100
    )

    result = historical_volatility(
        fx_rate_frame(indicator)
    )

    assert result == pytest.approx(expected)


def test_recent_volatility():
    indicator = make_indicator(
        [32, 33, 34],
        rolling=((date(2026, 1, 3), 5.25),),
    )

    assert currency_summary(indicator)[
        "recent_volatility_pct"
    ] == 5.25


def test_missing_recent_volatility(indicator):
    assert currency_summary(indicator)[
        "recent_volatility_pct"
    ] is None


def test_format_percentage():
    assert format_percent(5.3781) == "5.38%"


@pytest.mark.parametrize(
    "value",
    [None, float("nan"), float("inf")],
)
def test_unavailable_percentage(value):
    assert format_percent(value) == "Unavailable"
