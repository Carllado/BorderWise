import math

from datetime import date, timedelta

import numpy as np
import pytest

from engine.economic_data import normalize_observations

from engine.market_analytics import (
    MarketAnalyticsError,
    fx_log_returns,
    fx_statistics,
    rolling_fx_volatility,
    funding_exposure,
    year_over_year_inflation,
    rate_change_basis_points,
)


def make_series(values, sid="DEXTAUS"):
    start = date(2026, 1, 1)

    return normalize_observations(
        sid,
        [
            {
                "date": (
                    start + timedelta(days=i)
                ).isoformat(),
                "value": str(value),
            }
            for i, value in enumerate(values)
        ],
    )


@pytest.fixture
def fx():
    return make_series([32, 33, 31, 34])


def test_log_returns(fx):
    returns = fx_log_returns(fx)

    assert len(returns) == 3

    assert returns[0][1] == pytest.approx(
        math.log(33 / 32)
    )


def test_log_returns_additivity(fx):
    total = sum(
        value for _, value in fx_log_returns(fx)
    )

    assert total == pytest.approx(
        math.log(34 / 32)
    )


def test_return_dates(fx):
    assert fx_log_returns(fx)[0][0] == date(
        2026, 1, 2
    )


def test_observation_count(fx):
    result = fx_statistics(fx)

    assert result.observation_count == 4
    assert result.return_count == 3


def test_initial_and_latest_rate(fx):
    result = fx_statistics(fx)

    assert result.initial_rate == 32
    assert result.latest_rate == 34


def test_minimum_maximum(fx):
    result = fx_statistics(fx)

    assert result.minimum_rate == 31
    assert result.maximum_rate == 34


def test_average_rate(fx):
    assert fx_statistics(
        fx
    ).average_rate == pytest.approx(32.5)


def test_exchange_rate_change(fx):
    assert fx_statistics(
        fx
    ).exchange_rate_change_pct == pytest.approx(
        6.25
    )


def test_home_currency_change(fx):
    assert fx_statistics(
        fx
    ).home_currency_change_pct == pytest.approx(
        (32 / 34 - 1) * 100
    )


def test_daily_volatility(fx):
    expected = np.std(
        np.diff(np.log([32, 33, 31, 34])),
        ddof=1,
    ) * 100

    assert fx_statistics(
        fx
    ).daily_volatility_pct == pytest.approx(
        expected
    )


def test_annualized_volatility(fx):
    result = fx_statistics(fx)

    assert result.annualized_volatility_pct == (
        pytest.approx(
            result.daily_volatility_pct
            * math.sqrt(252)
        )
    )


def test_custom_annualization(fx):
    result = fx_statistics(fx, trading_days=365)

    assert result.annualized_volatility_pct == (
        pytest.approx(
            result.daily_volatility_pct
            * math.sqrt(365)
        )
    )


def test_constant_exchange_rate():
    result = fx_statistics(
        make_series([32, 32, 32])
    )

    assert result.annualized_volatility_pct == 0
    assert result.exchange_rate_change_pct == 0
    assert result.maximum_drawdown_pct == 0


def test_maximum_drawdown(fx):
    assert fx_statistics(
        fx
    ).maximum_drawdown_pct == pytest.approx(
        (1 - 31 / 33) * 100
    )


def test_increasing_series_no_drawdown():
    result = fx_statistics(
        make_series([30, 31, 32])
    )

    assert result.maximum_drawdown_pct == 0


def test_insufficient_observations():
    with pytest.raises(MarketAnalyticsError):
        fx_statistics(make_series([32, 33]))


@pytest.mark.parametrize(
    "days", [0, -1, True, float("nan")]
)
def test_invalid_annualization(fx, days):
    with pytest.raises(MarketAnalyticsError):
        fx_statistics(fx, trading_days=days)


def test_rolling_volatility_count(fx):
    result = rolling_fx_volatility(fx, window=2)

    assert len(result) == 2


def test_rolling_volatility_value(fx):
    result = rolling_fx_volatility(fx, window=2)

    expected = (
        np.std(
            np.diff(np.log([32, 33, 31])),
            ddof=1,
        )
        * math.sqrt(252)
        * 100
    )

    assert result[0][1] == pytest.approx(expected)


def test_rolling_volatility_date(fx):
    result = rolling_fx_volatility(fx, window=2)

    assert result[0][0] == date(2026, 1, 3)


@pytest.mark.parametrize(
    "window", [0, 1, -1, True, 2.5]
)
def test_invalid_rolling_window(fx, window):
    with pytest.raises(MarketAnalyticsError):
        rolling_fx_volatility(fx, window=window)


def test_rolling_insufficient_data(fx):
    with pytest.raises(MarketAnalyticsError):
        rolling_fx_volatility(fx, window=30)


def test_funding_cost(fx):
    result = funding_exposure(fx, 27000)

    assert result.initial_cost == 864000
    assert result.latest_cost == 918000
    assert result.cost_change == 54000


def test_funding_cost_range(fx):
    result = funding_exposure(fx, 1000)

    assert result.minimum_cost == 31000
    assert result.maximum_cost == 34000
    assert result.average_cost == 32500


def test_funding_cost_percentage(fx):
    result = funding_exposure(fx, 1000)

    assert result.cost_change_pct == (
        pytest.approx(6.25)
    )


@pytest.mark.parametrize(
    "amount", [0, -1, True, float("inf")]
)
def test_invalid_funding_amount(fx, amount):
    with pytest.raises(MarketAnalyticsError):
        funding_exposure(fx, amount)


def test_wrong_series_for_fx():
    series = make_series(
        [3, 4, 5], sid="FEDFUNDS"
    )

    with pytest.raises(MarketAnalyticsError):
        fx_statistics(series)


def test_missing_fx_observation():
    series = make_series([32, ".", 33, 34])

    result = fx_statistics(series)

    assert result.observation_count == 3
    assert result.return_count == 2


def test_yoy_inflation():
    series = normalize_observations(
        "CPIAUCSL",
        [
            {"date": "2025-01-01", "value": "300"},
            {"date": "2026-01-01", "value": "309"},
        ],
    )

    result = year_over_year_inflation(series)

    assert result[0][1] == pytest.approx(3)


def test_yoy_matching_months():
    series = normalize_observations(
        "CPIAUCSL",
        [
            {"date": "2025-01-01", "value": "300"},
            {"date": "2025-03-01", "value": "310"},
            {"date": "2026-01-01", "value": "306"},
            {"date": "2026-02-01", "value": "315"},
            {"date": "2026-03-01", "value": "341"},
        ],
    )

    result = year_over_year_inflation(series)

    assert len(result) == 2
    assert result[0][1] == pytest.approx(2)
    assert result[1][1] == pytest.approx(10)


def test_yoy_no_matching_months():
    series = normalize_observations(
        "CPIAUCSL",
        [
            {"date": "2025-01-01", "value": "300"},
            {"date": "2026-02-01", "value": "309"},
        ],
    )

    with pytest.raises(MarketAnalyticsError):
        year_over_year_inflation(series)


def test_wrong_series_for_inflation(fx):
    with pytest.raises(MarketAnalyticsError):
        year_over_year_inflation(fx)


@pytest.mark.parametrize(
    "sid", ["FEDFUNDS", "UNRATE", "DGS10"]
)
def test_basis_point_changes(sid):
    series = make_series(
        [4.0, 4.25, 3.75], sid=sid
    )

    result = rate_change_basis_points(series)

    assert result[0][1] == pytest.approx(25)
    assert result[1][1] == pytest.approx(-50)


def test_wrong_series_for_rate_change(fx):
    with pytest.raises(MarketAnalyticsError):
        rate_change_basis_points(fx)
