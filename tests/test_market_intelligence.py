from datetime import date, datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from engine.economic_cache import EconomicCache
from engine.economic_service import EconomicDataService
from engine.fred_client import FredConnectionError
from engine.market_intelligence import MarketIntelligence
from engine.market_analytics import MarketAnalyticsError


START = "2025-01-01"
END = "2026-01-31"

NOW = datetime(
    2026, 2, 1, 12, tzinfo=timezone.utc
)

FX_BASES = {
    "DEXTAUS": 32,
    "DEXJPUS": 150,
    "DEXINUS": 85,
    "DEXKOUS": 1400,
}


def synthetic_records(
    sid, start_date=None, end_date=None
):
    if sid in FX_BASES:
        base = FX_BASES[sid]

        return [
            {
                "date": (
                    date(2026, 1, 1)
                    + timedelta(days=i)
                ).isoformat(),
                "value": str(
                    base * (1 + i * 0.001)
                ),
            }
            for i in range(31)
        ] + [
            {
                "date": "2025-12-31",
                "value": str(base * 0.99),
            }
        ]

    if sid == "CPIAUCSL":
        return [
            {"date": "2025-01-01", "value": "300"},
            {"date": "2026-01-01", "value": "309"},
        ]

    return [
        {"date": "2025-12-01", "value": "4.00"},
        {"date": "2026-01-01", "value": "4.25"},
    ]


@pytest.fixture
def environment(tmp_path):
    client = Mock()

    client.get_observations.side_effect = (
        synthetic_records
    )

    factory = Mock(return_value=client)
    cache = EconomicCache(tmp_path)
    clock = [NOW]

    service = EconomicDataService(
        cache=cache,
        client_factory=factory,
        clock=lambda: clock[0],
    )

    intelligence = MarketIntelligence(
        service=service,
        clock=lambda: clock[0],
    )

    return intelligence, client, factory, cache, clock


@pytest.fixture
def snapshot(environment):
    intelligence = environment[0]

    return intelligence.build_snapshot(
        START, END
    )


def test_all_indicators_available(snapshot):
    assert len(snapshot.indicators) == 8
    assert snapshot.available_count == 8
    assert snapshot.unavailable_count == 0


def test_full_coverage(snapshot):
    assert snapshot.coverage == 1.0


def test_four_fx_indicators(snapshot):
    assert len(snapshot.fx_indicators) == 4


def test_generated_timestamp(snapshot):
    assert snapshot.generated_at == NOW


def test_snapshot_dates(snapshot):
    assert snapshot.start_date == date(2025, 1, 1)
    assert snapshot.end_date == date(2026, 1, 31)


def test_default_funding_amount(snapshot):
    assert snapshot.usd_amount == 27000


@pytest.mark.parametrize("sid", list(FX_BASES))
def test_fx_statistics_present(snapshot, sid):
    item = snapshot.get(sid)

    assert item.fx is not None
    assert item.fx.observation_count == 32
    assert item.fx.return_count == 31


@pytest.mark.parametrize("sid", list(FX_BASES))
def test_funding_exposure(snapshot, sid):
    item = snapshot.get(sid)

    assert item.exposure.latest_cost == pytest.approx(
        item.latest_value * 27000
    )


@pytest.mark.parametrize("sid", list(FX_BASES))
def test_rolling_volatility(snapshot, sid):
    assert (
        snapshot.get(sid).rolling_volatility_pct
        is not None
    )


def test_inflation(snapshot):
    item = snapshot.get("CPIAUCSL")

    assert item.yoy_inflation_pct == pytest.approx(3)
    assert item.yoy_inflation_date == date(2026, 1, 1)


@pytest.mark.parametrize(
    "sid", ["FEDFUNDS", "UNRATE", "DGS10"]
)
def test_rate_changes(snapshot, sid):
    item = snapshot.get(sid)

    assert item.change_basis_points == pytest.approx(25)


def test_data_provenance(snapshot):
    item = snapshot.get("DEXTAUS")

    assert item.source == "network"
    assert item.fetched_at == NOW
    assert item.latest_date == date(2026, 1, 31)


def test_data_quality(snapshot):
    item = snapshot.get("DEXTAUS")

    assert item.valid_records == 32
    assert item.missing_records == 0
    assert item.completeness == 1


def test_observation_age(snapshot):
    assert (
        snapshot.get("DEXTAUS").observation_age_days
        == 1
    )


def test_cache_age(snapshot):
    assert snapshot.get("DEXTAUS").cache_age_seconds == 0


def test_cold_start_request_count(environment):
    intelligence, client, *_ = environment

    intelligence.build_snapshot(START, END)

    assert client.get_observations.call_count == 8


def test_warm_cache_request_count(environment):
    intelligence, client, *_ = environment

    intelligence.build_snapshot(START, END)
    second = intelligence.build_snapshot(START, END)

    assert client.get_observations.call_count == 8

    assert all(
        item.source == "fresh_cache"
        for item in second.indicators
    )


def test_force_refresh(environment):
    intelligence, client, *_ = environment

    intelligence.build_snapshot(START, END)

    intelligence.build_snapshot(
        START, END, force_refresh=True
    )

    assert client.get_observations.call_count == 16


def test_custom_funding_amount(environment):
    intelligence = environment[0]

    result = intelligence.build_snapshot(
        START, END, usd_amount=1000
    )

    item = result.get("DEXTAUS")

    assert item.exposure.latest_cost == pytest.approx(
        item.latest_value * 1000
    )


def test_stale_snapshot(environment):
    intelligence, client, factory, cache, clock = environment

    intelligence.build_snapshot(START, END)

    clock[0] += timedelta(hours=25)

    factory.side_effect = FredConnectionError(
        "Simulated outage"
    )

    result = intelligence.build_snapshot(START, END)

    assert result.available_count == 8
    assert result.stale_count == 8

    assert all(
        item.warnings for item in result.indicators
    )


def test_stale_snapshot_disabled(environment):
    intelligence, client, factory, cache, clock = environment

    intelligence.build_snapshot(START, END)

    clock[0] += timedelta(hours=25)

    factory.side_effect = FredConnectionError(
        "Simulated outage"
    )

    result = intelligence.build_snapshot(
        START, END, allow_stale=False
    )

    assert result.available_count == 0
    assert result.unavailable_count == 8


def test_total_unavailability(environment):
    intelligence, client, factory, *_ = environment

    factory.side_effect = FredConnectionError(
        "Simulated outage"
    )

    result = intelligence.build_snapshot(START, END)

    assert result.coverage == 0
    assert result.available_count == 0

    assert all(
        item.latest_value is None
        for item in result.indicators
    )


def test_partial_unavailability(environment):
    intelligence, client, *_ = environment

    def partial(sid, **kwargs):
        if sid == "DEXJPUS":
            raise FredConnectionError("Unavailable")

        return synthetic_records(sid, **kwargs)

    client.get_observations.side_effect = partial

    result = intelligence.build_snapshot(START, END)

    assert result.available_count == 7
    assert result.unavailable_count == 1
    assert result.coverage == pytest.approx(0.875)

    assert not result.get("DEXJPUS").available
    assert result.get("DEXTAUS").available


def test_insufficient_analytics_data(environment):
    intelligence, client, *_ = environment

    def short_history(sid, **kwargs):
        if sid == "DEXTAUS":
            return [
                {"date": "2026-01-01", "value": "32"}
            ]

        return synthetic_records(sid, **kwargs)

    client.get_observations.side_effect = short_history

    result = intelligence.build_snapshot(START, END)

    item = result.get("DEXTAUS")

    assert item.available
    assert item.latest_value == 32
    assert item.fx is None
    assert item.rolling_volatility_pct is None
    assert item.warnings


def test_missing_observations_preserved(environment):
    intelligence, client, *_ = environment

    def missing(sid, **kwargs):
        records = synthetic_records(sid, **kwargs)

        if sid == "DEXTAUS":
            records.append(
                {"date": "2025-12-30", "value": "."}
            )

        return records

    client.get_observations.side_effect = missing

    result = intelligence.build_snapshot(START, END)

    item = result.get("DEXTAUS")

    assert item.missing_records == 1
    assert item.completeness == pytest.approx(32 / 33)


@pytest.mark.parametrize(
    "amount", [0, -1, True, float("nan")]
)
def test_invalid_funding_amount(environment, amount):
    intelligence, client, *_ = environment

    with pytest.raises(MarketAnalyticsError):
        intelligence.build_snapshot(
            START, END, usd_amount=amount
        )

    client.get_observations.assert_not_called()


def test_invalid_date_range(environment):
    intelligence, client, *_ = environment

    with pytest.raises(ValueError):
        intelligence.build_snapshot(END, START)

    client.get_observations.assert_not_called()


def test_normalized_series_lookup(snapshot):
    assert snapshot.get(" dextaus ") == (
        snapshot.get("DEXTAUS")
    )


def test_unavailable_data_not_fabricated(environment):
    intelligence, client, factory, *_ = environment

    factory.side_effect = FredConnectionError(
        "Simulated outage"
    )

    result = intelligence.build_snapshot(START, END)

    for item in result.indicators:
        assert item.fx is None
        assert item.exposure is None
        assert item.yoy_inflation_pct is None
        assert item.change_basis_points is None


def test_snapshot_fx_history(snapshot):
    item = snapshot.get("DEXTAUS")

    assert len(item.history) == 32
    assert item.history[-1][0] == item.latest_date
    assert item.history[-1][1] == item.latest_value


def test_snapshot_rolling_history(snapshot):
    item = snapshot.get("DEXTAUS")

    assert len(item.rolling_volatility_history) == 2

    assert item.rolling_volatility_history[-1][1] == (
        item.rolling_volatility_pct
    )


def test_snapshot_inflation_history(snapshot):
    item = snapshot.get("CPIAUCSL")

    assert len(item.inflation_history) == 1

    assert item.inflation_history[-1][1] == (
        item.yoy_inflation_pct
    )


def test_snapshot_rate_change_history(snapshot):
    item = snapshot.get("FEDFUNDS")

    assert len(item.rate_change_history) == 1

    assert item.rate_change_history[-1][1] == (
        item.change_basis_points
    )


def test_snapshot_unavailable_history(environment):
    intelligence, client, factory, *_ = environment

    factory.side_effect = FredConnectionError(
        "Simulated outage"
    )

    result = intelligence.build_snapshot(START, END)

    for item in result.indicators:
        assert item.history == ()
        assert item.rolling_volatility_history == ()
        assert item.inflation_history == ()
        assert item.rate_change_history == ()


def test_chart_creation_no_extra_requests(environment):
    from engine.market_chart_data import (
        fx_comparison_frame,
        funding_cost_frame,
        rolling_volatility_frame,
    )

    intelligence, client, *_ = environment

    result = intelligence.build_snapshot(START, END)

    fx_comparison_frame(result)

    for item in result.fx_indicators:
        funding_cost_frame(item, 27000)
        rolling_volatility_frame(item)

    assert client.get_observations.call_count == 8
