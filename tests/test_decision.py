"""Validation of BorderWise financial decision intelligence."""

from dataclasses import replace

import pytest

from data.demo_profiles import taiwan_student
from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)
from engine.decision import (
    Strategy,
    apply_strategy,
    compare_strategies,
    default_strategies,
    evaluate_strategy,
    pareto_frontier
)


@pytest.fixture
def profile():
    return taiwan_student()


@pytest.fixture
def config():
    return SimulationConfig(
        simulations=1000,
        seed=42
    )


@pytest.fixture
def rows(profile, config):
    return compare_strategies(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )


def test_default_strategy_count():
    assert len(default_strategies()) == 6


def test_baseline_events_unchanged(profile):
    events = profile["events"]

    assert apply_strategy(
        events,
        Strategy("Baseline")
    ) == list(events)


def test_first_transfer_advanced(profile):
    events = apply_strategy(
        profile["events"],
        Strategy("Earlier", 7)
    )

    first = next(
        e for e in events
        if e.kind == "transfer"
    )

    assert first.date == "2026-12-26"


def test_second_transfer_unchanged(profile):
    events = apply_strategy(
        profile["events"],
        Strategy("Earlier", 7)
    )

    transfers = [
        e for e in events
        if e.kind == "transfer"
    ]

    assert transfers[1].date == "2027-03-01"


def test_expenses_unchanged(profile):
    original = profile["events"]

    modified = apply_strategy(
        original,
        Strategy("Earlier", 7)
    )

    assert [
        e for e in original if e.kind == "expense"
    ] == [
        e for e in modified if e.kind == "expense"
    ]


def test_original_events_unchanged(profile):
    before = list(profile["events"])

    apply_strategy(
        profile["events"],
        Strategy("Earlier", 7)
    )

    assert profile["events"] == before


def test_baseline_matches_engine(profile, config, rows):
    direct = simulate_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )

    assert (
        rows[0]["financial_risk_probability"]
        == direct["financial_risk_probability"]
    )

    assert (
        rows[0]["p95_shortfall"]
        == direct["p95_shortfall"]
    )


def test_baseline_zero_reduction(rows):
    assert rows[0]["risk_reduction_pp"] == 0
    assert rows[0]["p95_gap_reduction"] == 0


def test_earlier_transfer_reduces_risk(rows):
    assert (
        rows[2]["shortfall_probability"]
        < rows[0]["shortfall_probability"]
    )


def test_reserve_reduces_gap(rows):
    assert (
        rows[4]["p95_shortfall"]
        <= rows[0]["p95_shortfall"]
    )


def test_reserve_preserves_transfer_failure_risk(rows):
    assert (
        rows[4]["transfer_failure_probability"]
        == rows[0]["transfer_failure_probability"]
    )


def test_combined_strategy_reduces_risk(rows):
    assert (
        rows[5]["financial_risk_probability"]
        <= rows[0]["financial_risk_probability"]
    )


def test_probability_bounds(rows):
    for row in rows:
        for key in [
            "shortfall_probability",
            "transfer_failure_probability",
            "financial_risk_probability",
            "fully_funded_probability"
        ]:
            assert 0 <= row[key] <= 1


def test_reproducibility(profile, config, rows):
    repeated = compare_strategies(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )

    assert rows == repeated


def test_common_random_draws(profile, config):
    events = profile["events"]

    modified = apply_strategy(
        events,
        Strategy("Earlier", 7, 2500)
    )

    base = simulate_risk(
        profile["initial_home"],
        profile["initial_usd"],
        events,
        config
    )

    alternative = simulate_risk(
        profile["initial_home"],
        profile["initial_usd"],
        modified,
        replace(config, additional_usd=2500)
    )

    for a, b in zip(
        base["scenarios"],
        alternative["scenarios"],
        strict=True
    ):
        for key in [
            "fx_shock_pct",
            "emergency_cost",
            "transfer_delay_days"
        ]:
            assert a[key] == b[key]


def test_invalid_advance():
    with pytest.raises(ValueError):
        Strategy("Invalid", -1)


def test_invalid_reserve():
    with pytest.raises(ValueError):
        Strategy("Invalid", 0, -500)


def test_invalid_name():
    with pytest.raises(ValueError):
        Strategy("")


def test_pareto_frontier():
    rows = [
        {
            "strategy": "A",
            "financial_risk_probability": 0.2,
            "additional_usd": 1000,
            "advance_days": 3
        },
        {
            "strategy": "B",
            "financial_risk_probability": 0.3,
            "additional_usd": 2000,
            "advance_days": 5
        },
        {
            "strategy": "C",
            "financial_risk_probability": 0.1,
            "additional_usd": 3000,
            "advance_days": 3
        }
    ]

    names = [
        r["strategy"]
        for r in pareto_frontier(rows)
    ]

    assert names == ["A", "C"]


def test_existing_reserve_preserved(profile, config):
    config = replace(
        config,
        additional_usd=1000
    )

    result = evaluate_strategy(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config,
        Strategy("Extra reserve", 0, 2000)
    )

    direct = simulate_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        replace(config, additional_usd=3000)
    )

    assert (
        result["p95_shortfall"]
        == direct["p95_shortfall"]
    )
