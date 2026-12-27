from dataclasses import FrozenInstanceError

import pytest

from engine.economic_indicators import (
    INDICATORS,
    get_indicator,
    get_fx_indicator,
    list_indicators,
)


def test_registry_contains_eight_indicators():
    assert len(INDICATORS) == 8


def test_registry_keys_match_series_ids():
    for key, indicator in INDICATORS.items():
        assert key == indicator.series_id


@pytest.mark.parametrize(
    "currency,series_id",
    [
        ("TWD", "DEXTAUS"),
        ("JPY", "DEXJPUS"),
        ("INR", "DEXINUS"),
        ("KRW", "DEXKOUS"),
    ],
)
def test_fx_currency_mapping(currency, series_id):
    indicator = get_fx_indicator(currency)

    assert indicator.series_id == series_id
    assert indicator.currency == currency
    assert indicator.category == "exchange_rate"
    assert indicator.unit == f"{currency} per USD"
    assert indicator.frequency == "daily"


def test_fx_currency_normalization():
    assert get_fx_indicator(" twd ").series_id == "DEXTAUS"


def test_series_id_normalization():
    assert get_indicator(" dextaus ").series_id == "DEXTAUS"


@pytest.mark.parametrize(
    "series_id,frequency,unit",
    [
        ("FEDFUNDS", "monthly", "percent"),
        ("CPIAUCSL", "monthly", "index"),
        ("UNRATE", "monthly", "percent"),
        ("DGS10", "daily", "percent"),
    ],
)
def test_macro_indicator_metadata(
    series_id, frequency, unit
):
    indicator = get_indicator(series_id)

    assert indicator.frequency == frequency
    assert indicator.unit == unit
    assert indicator.currency is None


def test_list_all_indicators():
    assert len(list_indicators()) == 8


def test_list_exchange_rates():
    assert len(list_indicators("exchange_rate")) == 4


def test_list_interest_rates():
    assert len(list_indicators("interest_rate")) == 2


def test_unknown_category():
    assert list_indicators("unknown") == ()


def test_unsupported_series():
    with pytest.raises(ValueError):
        get_indicator("UNKNOWN")


def test_unsupported_currency():
    with pytest.raises(ValueError):
        get_fx_indicator("UNKNOWN")


def test_invalid_series_type():
    with pytest.raises(TypeError):
        get_indicator(None)


def test_invalid_currency_type():
    with pytest.raises(TypeError):
        get_fx_indicator(None)


def test_indicator_is_immutable():
    indicator = get_indicator("DEXTAUS")

    with pytest.raises(FrozenInstanceError):
        indicator.unit = "USD per TWD"


def test_registry_is_immutable():
    with pytest.raises(TypeError):
        INDICATORS["NEW"] = get_indicator("DEXTAUS")


@pytest.mark.parametrize("series_id", list(INDICATORS))
def test_source_url(series_id):
    indicator = get_indicator(series_id)

    assert indicator.source == "FRED"
    assert indicator.source_url == (
        f"https://fred.stlouisfed.org/series/{series_id}"
    )
