import json

from datetime import date, datetime, timedelta, timezone

import pytest

from engine.economic_cache import (
    EconomicCache,
    EconomicCacheError,
    default_ttl,
)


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
    return EconomicCache(tmp_path / "cache")


@pytest.fixture
def entry(cache):
    return cache.save(
        "DEXTAUS", START, END, ROWS, NOW
    )


def test_cache_miss(cache):
    assert cache.load("DEXTAUS", START, END) is None


def test_save_and_load(cache, entry):
    restored = cache.load("DEXTAUS", START, END)
    assert restored == entry


def test_preserves_missing_records(cache, entry):
    restored = cache.load("DEXTAUS", START, END)

    assert restored.series.total_records == 3
    assert restored.series.valid_records == 2
    assert restored.series.missing_records == 1
    assert restored.series.completeness == pytest.approx(2/3)


def test_cache_file_exists(cache, entry):
    assert cache.path_for(
        "DEXTAUS", START, END
    ).is_file()


def test_series_specific_cache_keys(cache):
    assert cache.path_for(
        "DEXTAUS", START, END
    ) != cache.path_for(
        "DEXJPUS", START, END
    )


def test_date_specific_cache_keys(cache):
    assert cache.path_for(
        "DEXTAUS", START, END
    ) != cache.path_for(
        "DEXTAUS", START, "2026-02-28"
    )


def test_normalized_cache_keys(cache):
    assert cache.path_for(
        " dextaus ", START, END
    ) == cache.path_for(
        "DEXTAUS", START, END
    )


def test_date_object_keys(cache):
    assert cache.path_for(
        "DEXTAUS", START, END
    ) == cache.path_for(
        "DEXTAUS",
        date(2026, 1, 1),
        date(2026, 1, 31),
    )


def test_daily_ttl():
    assert default_ttl("DEXTAUS") == 21600


def test_monthly_ttl():
    assert default_ttl("CPIAUCSL") == 86400


def test_fresh_cache(entry):
    assert entry.is_fresh(
        NOW + timedelta(hours=5)
    )


def test_expired_cache(entry):
    assert not entry.is_fresh(
        NOW + timedelta(hours=7)
    )


def test_exact_expiration_boundary(entry):
    assert not entry.is_fresh(
        NOW + timedelta(hours=6)
    )


def test_future_timestamp_not_fresh(entry):
    assert not entry.is_fresh(
        NOW - timedelta(seconds=1)
    )


def test_custom_ttl(entry):
    assert entry.is_fresh(
        NOW + timedelta(seconds=59),
        ttl_seconds=60,
    )


@pytest.mark.parametrize(
    "ttl", [0, -1, float("inf"), float("nan"), True]
)
def test_invalid_ttl(entry, ttl):
    with pytest.raises(ValueError):
        entry.is_fresh(NOW, ttl_seconds=ttl)


def test_cache_age(entry):
    assert entry.age_seconds(
        NOW + timedelta(minutes=5)
    ) == 300


def test_observation_age(entry):
    assert entry.observation_age_days(
        date(2026, 2, 1)
    ) == 26


def test_invalid_date_range(cache):
    with pytest.raises(ValueError):
        cache.path_for("DEXTAUS", END, START)


def test_invalid_date_format(cache):
    with pytest.raises(ValueError):
        cache.path_for("DEXTAUS", "invalid", END)


def test_unknown_series(cache):
    with pytest.raises(ValueError):
        cache.path_for("UNKNOWN", START, END)


def test_empty_series_rejected(cache):
    with pytest.raises(EconomicCacheError):
        cache.save("DEXTAUS", START, END, [], NOW)


def test_all_missing_series_rejected(cache):
    with pytest.raises(EconomicCacheError):
        cache.save(
            "DEXTAUS", START, END,
            [{"date": "2026-01-02", "value": "."}],
            NOW,
        )


def test_out_of_range_observation(cache):
    with pytest.raises(EconomicCacheError):
        cache.save(
            "DEXTAUS", START, END,
            [{"date": "2025-12-31", "value": "32"}],
            NOW,
        )


def test_naive_timestamp_rejected(cache):
    with pytest.raises(ValueError):
        cache.save(
            "DEXTAUS", START, END, ROWS,
            datetime(2026, 2, 1),
        )


def test_corrupted_json(cache, entry):
    path = cache.path_for("DEXTAUS", START, END)
    path.write_text("invalid JSON")

    with pytest.raises(EconomicCacheError):
        cache.load("DEXTAUS", START, END)


@pytest.mark.parametrize(
    "field,value",
    [
        ("schema_version", 999),
        ("series_id", "DEXJPUS"),
        ("source", "UNKNOWN"),
        ("start_date", "2025-01-01"),
        ("end_date", "2025-01-31"),
        ("fetched_at", "invalid"),
        ("records", []),
    ],
)
def test_invalid_cache_contents(
    cache, entry, field, value
):
    path = cache.path_for("DEXTAUS", START, END)

    payload = json.loads(path.read_text())
    payload[field] = value

    path.write_text(json.dumps(payload))

    with pytest.raises(EconomicCacheError):
        cache.load("DEXTAUS", START, END)


def test_cache_overwrite(cache, entry):
    updated = cache.save(
        "DEXTAUS", START, END,
        [{"date": "2026-01-06", "value": "34"}],
        NOW + timedelta(hours=1),
    )

    assert cache.load(
        "DEXTAUS", START, END
    ) == updated


def test_no_temporary_files(cache, entry):
    assert list(cache.directory.glob("*.tmp")) == []


def test_no_unrelated_fields_saved(cache):
    cache.save(
        "DEXTAUS", START, END,
        [{
            "date": "2026-01-02",
            "value": "32",
            "api_key": "synthetic-secret",
        }],
        NOW,
    )

    contents = cache.path_for(
        "DEXTAUS", START, END
    ).read_text()

    assert "api_key" not in contents
    assert "synthetic-secret" not in contents


def test_failed_refresh_preserves_cache(cache, entry):
    with pytest.raises(EconomicCacheError):
        cache.save("DEXTAUS", START, END, [], NOW)

    assert cache.load(
        "DEXTAUS", START, END
    ) == entry
