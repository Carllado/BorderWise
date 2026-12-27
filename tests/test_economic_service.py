from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from engine.economic_cache import (
    EconomicCache,
    EconomicCacheError,
)
from engine.economic_service import (
    EconomicDataService,
    EconomicServiceError,
    DataSource,
)
from engine.fred_client import (
    FredConnectionError,
    FredConfigurationError,
    FredHTTPError,
)


SID = "DEXTAUS"
START = "2026-01-01"
END = "2026-01-31"

NOW = datetime(
    2026, 2, 1, 12, tzinfo=timezone.utc
)

ROWS = [
    {"date": "2026-01-02", "value": "32"},
    {"date": "2026-01-05", "value": "."},
    {"date": "2026-01-06", "value": "33"},
]


@pytest.fixture
def cache(tmp_path):
    return EconomicCache(tmp_path)


@pytest.fixture
def client():
    mock = Mock()
    mock.get_observations.return_value = ROWS
    return mock


@pytest.fixture
def factory(client):
    return Mock(return_value=client)


@pytest.fixture
def service(cache, factory):
    return EconomicDataService(
        cache=cache,
        client_factory=factory,
        clock=lambda: NOW,
    )


def seed(cache, age_hours=0):
    return cache.save(
        SID, START, END, ROWS,
        fetched_at=NOW - timedelta(hours=age_hours),
    )


def test_cold_cache(service, client):
    result = service.get_series(SID, START, END)

    assert result.source == DataSource.NETWORK
    assert result.series.valid_records == 2
    client.get_observations.assert_called_once()


def test_network_result_persisted(service, cache):
    result = service.get_series(SID, START, END)

    assert cache.load(SID, START, END) == result.entry


def test_fresh_cache(service, cache, factory):
    seed(cache)

    result = service.get_series(SID, START, END)

    assert result.source == DataSource.FRESH_CACHE
    factory.assert_not_called()


def test_second_request_uses_cache(service, client):
    service.get_series(SID, START, END)

    result = service.get_series(SID, START, END)

    assert result.source == DataSource.FRESH_CACHE
    assert client.get_observations.call_count == 1


def test_expired_cache_refresh(service, cache, client):
    seed(cache, age_hours=7)

    result = service.get_series(SID, START, END)

    assert result.source == DataSource.NETWORK
    client.get_observations.assert_called_once()


def test_force_refresh(service, cache, client):
    seed(cache)

    result = service.get_series(
        SID, START, END, force_refresh=True
    )

    assert result.source == DataSource.NETWORK
    client.get_observations.assert_called_once()


@pytest.mark.parametrize(
    "error",
    [
        FredConnectionError("Offline"),
        FredHTTPError(429),
        FredHTTPError(500),
    ],
)
def test_stale_fallback(service, cache, client, error):
    original = seed(cache, age_hours=7)

    client.get_observations.side_effect = error

    result = service.get_series(SID, START, END)

    assert result.source == DataSource.STALE_CACHE
    assert result.is_stale
    assert result.entry == original
    assert result.warnings


def test_missing_api_key_fallback(service, cache, factory):
    seed(cache, age_hours=7)

    factory.side_effect = FredConfigurationError(
        "Missing key"
    )

    result = service.get_series(SID, START, END)

    assert result.is_stale


def test_no_cache_and_offline(service, client):
    client.get_observations.side_effect = (
        FredConnectionError("Offline")
    )

    with pytest.raises(EconomicServiceError):
        service.get_series(SID, START, END)


def test_stale_fallback_disabled(service, cache, client):
    seed(cache, age_hours=7)

    client.get_observations.side_effect = (
        FredConnectionError("Offline")
    )

    with pytest.raises(EconomicServiceError):
        service.get_series(
            SID, START, END, allow_stale=False
        )


def test_cache_too_old(service, cache, client):
    seed(cache, age_hours=169)

    client.get_observations.side_effect = (
        FredConnectionError("Offline")
    )

    with pytest.raises(EconomicServiceError):
        service.get_series(SID, START, END)


def test_max_stale_boundary(service, cache, client):
    seed(cache, age_hours=168)

    client.get_observations.side_effect = (
        FredConnectionError("Offline")
    )

    assert service.get_series(
        SID, START, END
    ).is_stale


def test_future_cache_rejected(service, cache, client):
    seed(cache, age_hours=-1)

    client.get_observations.side_effect = (
        FredConnectionError("Offline")
    )

    with pytest.raises(EconomicServiceError):
        service.get_series(SID, START, END)


@pytest.mark.parametrize(
    "records",
    [
        [],
        [{"date": "2026-01-02", "value": "."}],
        [{"date": "2026-01-02", "value": "-1"}],
        [{"date": "2025-01-02", "value": "32"}],
    ],
)
def test_invalid_refresh_preserves_cache(
    service, cache, client, records
):
    original = seed(cache, age_hours=7)

    client.get_observations.return_value = records

    result = service.get_series(SID, START, END)

    assert result.is_stale
    assert result.entry == original
    assert cache.load(SID, START, END) == original


def test_corrupted_cache_recovered(service, cache):
    seed(cache)

    cache.path_for(
        SID, START, END
    ).write_text("invalid JSON")

    result = service.get_series(SID, START, END)

    assert result.source == DataSource.NETWORK
    assert result.warnings
    assert cache.load(SID, START, END) == result.entry


def test_corrupted_cache_and_offline(
    service, cache, client
):
    seed(cache)

    cache.path_for(
        SID, START, END
    ).write_text("invalid JSON")

    client.get_observations.side_effect = (
        FredConnectionError("Offline")
    )

    with pytest.raises(EconomicServiceError):
        service.get_series(SID, START, END)


def test_cache_write_failure(
    service, cache, monkeypatch
):
    def fail(*args, **kwargs):
        raise EconomicCacheError("Storage unavailable")

    monkeypatch.setattr(cache, "save", fail)

    result = service.get_series(SID, START, END)

    assert result.source == DataSource.NETWORK
    assert result.series.valid_records == 2
    assert result.warnings


def test_missing_records_preserved(service):
    result = service.get_series(SID, START, END)

    assert result.series.total_records == 3
    assert result.series.missing_records == 1


def test_error_message_sanitized(service, client):
    client.get_observations.side_effect = (
        FredConnectionError("synthetic-secret")
    )

    with pytest.raises(EconomicServiceError) as exc:
        service.get_series(SID, START, END)

    assert "synthetic-secret" not in str(exc.value)


def test_invalid_request(service, factory):
    with pytest.raises(ValueError):
        service.get_series(SID, END, START)

    factory.assert_not_called()


@pytest.mark.parametrize(
    "age", [-1, float("nan"), float("inf"), True]
)
def test_invalid_max_stale_age(age):
    with pytest.raises(ValueError):
        EconomicDataService(max_stale_seconds=age)


def test_retrieval_timestamp(service):
    result = service.get_series(SID, START, END)

    assert result.entry.fetched_at == NOW


def test_successful_refresh_replaces_cache(
    service, cache, client
):
    seed(cache, age_hours=7)

    client.get_observations.return_value = [
        {"date": "2026-01-06", "value": "34"}
    ]

    result = service.get_series(SID, START, END)

    assert result.series.latest.value == 34
    assert cache.load(SID, START, END) == result.entry
