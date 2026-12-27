from dataclasses import replace
from datetime import date

import pandas as pd
import pytest

from engine.market_intelligence import (
    IndicatorSnapshot,
    MarketSnapshot,
)

from engine.market_analytics import MarketAnalyticsError

from engine.market_chart_data import (
    observation_frame,
    fx_rate_frame,
    normalized_fx_frame,
    rolling_volatility_frame,
    funding_cost_frame,
    inflation_frame,
    rate_change_frame,
    fx_comparison_frame,
)


D1 = date(2026, 1, 1)
D2 = date(2026, 1, 2)
D3 = date(2026, 1, 3)


@pytest.fixture
def twd():
    return IndicatorSnapshot(
        series_id="DEXTAUS",
        name="Taiwan Dollar",
        available=True,
        currency="TWD",
        history=(
            (D1, 32.0),
            (D2, 33.0),
            (D3, 34.0),
        ),
        rolling_volatility_history=(
            (D2, 5.0),
            (D3, 6.0),
        ),
    )


@pytest.fixture
def jpy():
    return IndicatorSnapshot(
        series_id="DEXJPUS",
        name="Japanese Yen",
        available=True,
        currency="JPY",
        history=(
            (D2, 150.0),
            (D3, 165.0),
        ),
    )


@pytest.fixture
def cpi():
    return IndicatorSnapshot(
        series_id="CPIAUCSL",
        name="US CPI",
        available=True,
        history=((D1, 300.0),),
        inflation_history=((D1, 3.0),),
    )


@pytest.fixture
def rates():
    return IndicatorSnapshot(
        series_id="FEDFUNDS",
        name="Federal Funds Rate",
        available=True,
        history=((D1, 4.0), (D2, 4.25)),
        rate_change_history=((D2, 25.0),),
    )


def snapshot_for(*items):
    from datetime import datetime, timezone

    return MarketSnapshot(
        generated_at=datetime.now(timezone.utc),
        start_date=D1,
        end_date=D3,
        usd_amount=27000,
        indicators=tuple(items),
    )


def test_observation_columns(twd):
    assert list(observation_frame(twd).columns) == [
        "date", "value"
    ]


def test_observation_count(twd):
    assert len(observation_frame(twd)) == 3


def test_observation_dates(twd):
    frame = observation_frame(twd)

    assert frame["date"].iloc[0] == pd.Timestamp(D1)


def test_observation_numeric_dtype(twd):
    frame = observation_frame(twd)

    assert pd.api.types.is_float_dtype(frame["value"])


def test_fx_columns(twd):
    assert list(fx_rate_frame(twd).columns) == [
        "date", "exchange_rate"
    ]


def test_fx_values(twd):
    assert fx_rate_frame(twd)[
        "exchange_rate"
    ].tolist() == [32, 33, 34]


def test_fx_wrong_indicator(cpi):
    with pytest.raises(MarketAnalyticsError):
        fx_rate_frame(cpi)


def test_normalized_initial(twd):
    frame = normalized_fx_frame(twd)

    assert frame["index"].iloc[0] == 100


def test_normalized_latest(twd):
    frame = normalized_fx_frame(twd)

    assert frame["index"].iloc[-1] == (
        pytest.approx(106.25)
    )


def test_rolling_columns(twd):
    assert list(
        rolling_volatility_frame(twd).columns
    ) == [
        "date", "annualized_volatility_pct"
    ]


def test_rolling_values(twd):
    frame = rolling_volatility_frame(twd)

    assert frame[
        "annualized_volatility_pct"
    ].tolist() == [5, 6]


def test_rolling_wrong_indicator(cpi):
    with pytest.raises(MarketAnalyticsError):
        rolling_volatility_frame(cpi)


def test_funding_cost(twd):
    frame = funding_cost_frame(twd, 27000)

    assert frame["funding_cost"].tolist() == [
        864000, 891000, 918000
    ]


def test_custom_funding_cost(twd):
    frame = funding_cost_frame(twd, 1000)

    assert frame["funding_cost"].iloc[-1] == 34000


@pytest.mark.parametrize(
    "amount", [0, -1, True, float("nan")]
)
def test_invalid_funding_amount(twd, amount):
    with pytest.raises(MarketAnalyticsError):
        funding_cost_frame(twd, amount)


def test_funding_overflow(twd):
    with pytest.raises(MarketAnalyticsError):
        funding_cost_frame(twd, 1e308)


def test_inflation_frame(cpi):
    frame = inflation_frame(cpi)

    assert frame["inflation_pct"].tolist() == [3]


def test_wrong_inflation_indicator(twd):
    with pytest.raises(MarketAnalyticsError):
        inflation_frame(twd)


def test_rate_change_frame(rates):
    frame = rate_change_frame(rates)

    assert frame[
        "change_basis_points"
    ].tolist() == [25]


def test_wrong_rate_change_indicator(twd):
    with pytest.raises(MarketAnalyticsError):
        rate_change_frame(twd)


@pytest.mark.parametrize(
    "function",
    [
        observation_frame,
        fx_rate_frame,
        normalized_fx_frame,
        rolling_volatility_frame,
    ],
)
def test_empty_fx_frames(twd, function):
    empty = replace(
        twd,
        available=False,
        history=(),
        rolling_volatility_history=(),
    )

    assert function(empty).empty


def test_empty_funding_frame(twd):
    empty = replace(twd, history=())

    assert funding_cost_frame(empty, 1000).empty


def test_empty_inflation_frame(cpi):
    empty = replace(cpi, inflation_history=())

    assert inflation_frame(empty).empty


def test_empty_rate_change_frame(rates):
    empty = replace(rates, rate_change_history=())

    assert rate_change_frame(empty).empty


def test_frame_mutation_does_not_change_snapshot(twd):
    frame = fx_rate_frame(twd)

    frame.loc[0, "exchange_rate"] = 999

    assert twd.history[0][1] == 32


def test_comparison_common_base(twd, jpy):
    frame = fx_comparison_frame(
        snapshot_for(twd, jpy)
    )

    assert frame["date"].min() == pd.Timestamp(D2)

    for _, group in frame.groupby("currency"):
        assert group["index"].iloc[0] == 100


def test_comparison_latest_values(twd, jpy):
    frame = fx_comparison_frame(
        snapshot_for(twd, jpy)
    )

    latest = frame.groupby("currency")[
        "index"
    ].last()

    assert latest["TWD"] == pytest.approx(
        34 / 33 * 100
    )

    assert latest["JPY"] == pytest.approx(110)


def test_comparison_currency_count(twd, jpy):
    frame = fx_comparison_frame(
        snapshot_for(twd, jpy)
    )

    assert frame["currency"].nunique() == 2


def test_comparison_excludes_unavailable(twd, jpy):
    unavailable = replace(
        jpy,
        available=False,
        history=(),
    )

    frame = fx_comparison_frame(
        snapshot_for(twd, unavailable)
    )

    assert frame["currency"].unique().tolist() == [
        "TWD"
    ]


def test_comparison_excludes_macro(twd, cpi):
    frame = fx_comparison_frame(
        snapshot_for(twd, cpi)
    )

    assert frame["currency"].nunique() == 1


def test_comparison_no_common_date(twd, jpy):
    separate = replace(
        jpy,
        history=((date(2025, 1, 1), 150.0),),
    )

    assert fx_comparison_frame(
        snapshot_for(twd, separate)
    ).empty


def test_comparison_empty_snapshot():
    assert fx_comparison_frame(
        snapshot_for()
    ).empty
