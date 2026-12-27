from datetime import date
from dataclasses import FrozenInstanceError

import pytest

from engine.economic_data import (
    EconomicDataError,
    normalize_observations,
)


def record(value, day="2026-01-02"):
    return {"date": day, "value": value}


def test_numeric_conversion():
    series = normalize_observations(
        "DEXTAUS", [record("33.14")]
    )

    assert series.latest.value == 33.14
    assert series.latest.date == date(2026, 1, 2)


def test_series_metadata():
    series = normalize_observations("DEXTAUS", [])

    assert series.indicator.currency == "TWD"
    assert series.indicator.unit == "TWD per USD"


def test_chronological_sorting():
    series = normalize_observations(
        "DEXTAUS",
        [
            record("33", "2026-01-05"),
            record("32", "2026-01-02"),
        ],
    )

    assert series.first.value == 32
    assert series.latest.value == 33


@pytest.mark.parametrize("value", [".", "", " ", None])
def test_missing_values(value):
    series = normalize_observations(
        "DEXTAUS", [record(value)]
    )

    assert series.valid_records == 0
    assert series.missing_records == 1
    assert series.total_records == 1


def test_completeness():
    series = normalize_observations(
        "DEXTAUS",
        [
            record("32", "2026-01-02"),
            record(".", "2026-01-05"),
            record("33", "2026-01-06"),
        ],
    )

    assert series.total_records == 3
    assert series.valid_records == 2
    assert series.missing_records == 1
    assert series.completeness == pytest.approx(2 / 3)


def test_empty_series():
    series = normalize_observations("DEXTAUS", [])

    assert series.first is None
    assert series.latest is None
    assert series.minimum is None
    assert series.maximum is None
    assert series.completeness == 0


def test_minimum_maximum():
    series = normalize_observations(
        "DEXTAUS",
        [
            record("33", "2026-01-02"),
            record("31", "2026-01-05"),
            record("32", "2026-01-06"),
        ],
    )

    assert series.minimum == 31
    assert series.maximum == 33


@pytest.mark.parametrize(
    "value", ["NaN", "inf", "-inf", "invalid", True, []]
)
def test_invalid_values(value):
    with pytest.raises(EconomicDataError):
        normalize_observations(
            "DEXTAUS", [record(value)]
        )


@pytest.mark.parametrize("value", [0, -1, "-32"])
def test_invalid_exchange_rates(value):
    with pytest.raises(EconomicDataError):
        normalize_observations(
            "DEXTAUS", [record(value)]
        )


@pytest.mark.parametrize("value", [0, -1])
def test_invalid_cpi(value):
    with pytest.raises(EconomicDataError):
        normalize_observations(
            "CPIAUCSL", [record(value)]
        )


@pytest.mark.parametrize("value", [-0.5, 0, 4.25])
def test_valid_interest_rates(value):
    series = normalize_observations(
        "FEDFUNDS", [record(value)]
    )

    assert series.latest.value == value


@pytest.mark.parametrize("value", [-1, 101])
def test_invalid_unemployment(value):
    with pytest.raises(EconomicDataError):
        normalize_observations(
            "UNRATE", [record(value)]
        )


@pytest.mark.parametrize(
    "day", ["invalid", "2026-02-30", "20260102", None]
)
def test_invalid_dates(day):
    with pytest.raises(EconomicDataError):
        normalize_observations(
            "DEXTAUS", [record("32", day)]
        )


def test_duplicate_dates():
    with pytest.raises(EconomicDataError):
        normalize_observations(
            "DEXTAUS", [record("32"), record("33")]
        )


def test_duplicate_missing_date():
    with pytest.raises(EconomicDataError):
        normalize_observations(
            "DEXTAUS", [record("."), record("33")]
        )


@pytest.mark.parametrize(
    "records",
    [None, {}, "invalid", [None], [{}], [{"date": "2026-01-02"}]]
)
def test_invalid_record_structure(records):
    with pytest.raises(EconomicDataError):
        normalize_observations("DEXTAUS", records)


def test_serialization():
    series = normalize_observations(
        "DEXTAUS", [record("33.14")]
    )

    assert series.to_records() == [
        {"date": "2026-01-02", "value": 33.14}
    ]


def test_round_trip():
    original = normalize_observations(
        "DEXTAUS", [record("33.14")]
    )

    restored = normalize_observations(
        "DEXTAUS", original.to_records()
    )

    assert original == restored


def test_series_immutability():
    series = normalize_observations(
        "DEXTAUS", [record("33.14")]
    )

    with pytest.raises(FrozenInstanceError):
        series.total_records = 99


def test_observation_immutability():
    series = normalize_observations(
        "DEXTAUS", [record("33.14")]
    )

    with pytest.raises(FrozenInstanceError):
        series.latest.value = 100


def test_no_missing_value_interpolation():
    series = normalize_observations(
        "DEXTAUS",
        [
            record("32", "2026-01-02"),
            record(".", "2026-01-05"),
            record("34", "2026-01-06"),
        ],
    )

    assert len(series.observations) == 2
    assert [x.value for x in series.observations] == [32, 34]
