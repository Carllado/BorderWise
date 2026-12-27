"""Validation of market data quality and provenance."""

from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from ui.market_data_quality import (
    build_quality_frame,
    quality_summary,
)


def make_indicator(**overrides):
    values = {
        "series_id": "DEXTAUS",
        "name": "Taiwan Dollar",
        "available": True,
        "source": "fresh_cache",
        "latest_date": date(2026, 12, 18),
        "valid_records": 992,
        "missing_records": 43,
        "fetched_at": datetime(
            2026, 12, 26, 12, 0,
            tzinfo=timezone.utc,
        ),
        "cache_age_seconds": 7200,
        "observation_age_days": 8,
        "warnings": (),
    }

    values.update(overrides)

    return SimpleNamespace(**values)


def make_frame(*indicators):
    snapshot = SimpleNamespace(
        indicators=indicators
    )

    return build_quality_frame(snapshot)


def test_indicator_identity():
    frame = make_frame(make_indicator())

    assert frame.iloc[0]["Indicator"] == "DEXTAUS"


def test_record_completeness():
    frame = make_frame(make_indicator())

    assert frame.iloc[0][
        "Completeness (%)"
    ] == pytest.approx(992 / 1035 * 100)


def test_complete_records():
    frame = make_frame(
        make_indicator(
            valid_records=100,
            missing_records=0,
        )
    )

    assert frame.iloc[0]["Completeness (%)"] == 100


def test_all_records_missing():
    frame = make_frame(
        make_indicator(
            valid_records=0,
            missing_records=100,
        )
    )

    assert frame.iloc[0]["Completeness (%)"] == 0


def test_zero_returned_records():
    frame = make_frame(
        make_indicator(
            valid_records=0,
            missing_records=0,
        )
    )

    assert frame.iloc[0]["Completeness (%)"] is None


def test_aggregate_record_counts():
    frame = make_frame(
        make_indicator(),
        make_indicator(
            series_id="DEXJPUS",
            valid_records=100,
            missing_records=10,
        ),
    )

    result = quality_summary(frame)

    assert result["valid"] == 1092
    assert result["missing"] == 53
    assert result["total"] == 1145


def test_weighted_completeness():
    frame = make_frame(
        make_indicator(
            valid_records=90,
            missing_records=10,
        ),
        make_indicator(
            series_id="DEXJPUS",
            valid_records=1,
            missing_records=9,
        ),
    )

    result = quality_summary(frame)

    assert result["completeness_pct"] == pytest.approx(
        91 / 110 * 100
    )


def test_no_records_summary():
    frame = make_frame(
        make_indicator(
            valid_records=0,
            missing_records=0,
        )
    )

    assert quality_summary(frame)[
        "completeness_pct"
    ] is None


def test_cache_age_conversion():
    frame = make_frame(make_indicator())

    assert frame.iloc[0]["Cache age (hours)"] == 2


def test_observation_age():
    frame = make_frame(make_indicator())

    assert frame.iloc[0]["Observation age (days)"] == 8


def test_retrieval_timestamp():
    frame = make_frame(make_indicator())

    assert frame.iloc[0]["Retrieved at"] == (
        "2026-12-26T12:00:00+00:00"
    )


def test_latest_observation():
    frame = make_frame(make_indicator())

    assert frame.iloc[0]["Latest observation"] == (
        "2026-12-18"
    )


def test_original_source():
    frame = make_frame(make_indicator())

    assert frame.iloc[0]["Original source"] == (
        "https://fred.stlouisfed.org/series/DEXTAUS"
    )


def test_indicator_frequency():
    frame = make_frame(make_indicator())

    assert frame.iloc[0]["Frequency"].lower() == "daily"


def test_stale_cache_count():
    frame = make_frame(
        make_indicator(source="stale_cache"),
        make_indicator(
            series_id="DEXJPUS",
            source="fresh_cache",
        ),
    )

    assert quality_summary(frame)["stale"] == 1


def test_partial_indicator_coverage():
    frame = make_frame(
        make_indicator(),
        make_indicator(
            series_id="DEXJPUS",
            available=False,
            valid_records=0,
            missing_records=0,
        ),
    )

    result = quality_summary(frame)

    assert result["indicators"] == 2
    assert result["available"] == 1


def test_unavailable_metadata():
    frame = make_frame(
        make_indicator(
            available=False,
            source=None,
            latest_date=None,
            fetched_at=None,
            cache_age_seconds=None,
            observation_age_days=None,
        )
    )

    row = frame.iloc[0]

    assert row["Source"] == "Unavailable"
    assert row["Latest observation"] == "Unavailable"
    assert row["Retrieved at"] == "Unavailable"


def test_indicator_warnings():
    frame = make_frame(
        make_indicator(
            warnings=(
                "Older cached data",
                "Missing observations",
            )
        )
    )

    assert frame.iloc[0]["Warnings"] == (
        "Older cached data | Missing observations"
    )


def test_csv_export():
    frame = make_frame(make_indicator())

    csv = frame.to_csv(index=False)

    assert "DEXTAUS" in csv
    assert "Completeness (%)" in csv
    assert "2026-12-18" in csv


def test_snapshot_not_modified():
    indicator = make_indicator()

    original = vars(indicator).copy()

    make_frame(indicator)

    assert vars(indicator) == original
