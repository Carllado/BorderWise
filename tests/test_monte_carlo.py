from dataclasses import replace

import pytest

from data.demo_profiles import taiwan_student
from engine.cashflow import project_cashflow
from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk,
    empirical_percentile
)


PROFILE = taiwan_student()


def run(config):
    return simulate_risk(
        PROFILE["initial_home"],
        PROFILE["initial_usd"],
        PROFILE["events"],
        config
    )


BASE = SimulationConfig(
    simulations=200,
    fx_std_pct=0,
    emergency_probability=1,
    emergency_min=2500,
    emergency_mode=2500,
    emergency_max=2500,
    max_transfer_delay=0
)


def test_simulation_count():
    assert len(run(BASE)["scenarios"]) == 200


def test_deterministic_equivalence():
    expected = project_cashflow(
        PROFILE["initial_home"],
        PROFILE["initial_usd"],
        PROFILE["events"]
    )
    result = run(BASE)

    assert result["mean_shortfall"] == pytest.approx(
        expected["maximum_shortfall"]
    )
    assert result["mean_ending_usd"] == pytest.approx(
        expected["ending_usd"]
    )
    assert result["mean_ending_home"] == pytest.approx(
        expected["ending_home"]
    )


def test_known_shortfall():
    assert run(BASE)["p95_shortfall"] == 700


def test_known_ending_usd():
    assert run(BASE)["mean_ending_usd"] == 2200


def test_no_emergency():
    config = replace(BASE, emergency_probability=0)
    assert run(config)["shortfall_probability"] == 0


def test_certain_emergency():
    assert run(BASE)["shortfall_probability"] == 1


def test_additional_reserve():
    config = replace(BASE, additional_usd=700)
    assert run(config)["shortfall_probability"] == 0


def test_severe_currency_shock():
    config = replace(BASE, fx_mean_pct=15)
    assert run(config)["transfer_failure_probability"] == 1


def test_baseline_transfer_success():
    assert run(BASE)["transfer_failure_probability"] == 0


def test_seed_reproducibility():
    config = SimulationConfig(simulations=200)
    assert run(config) == run(config)


def test_different_seeds():
    config = SimulationConfig(simulations=200)
    assert run(config)["scenarios"] != run(
        replace(config, seed=43)
    )["scenarios"]


def test_probability_bounds():
    result = run(SimulationConfig(simulations=200))

    for key in (
        "shortfall_probability",
        "transfer_failure_probability",
        "financial_risk_probability",
        "fully_funded_probability"
    ):
        assert 0 <= result[key] <= 1


def test_probability_complement():
    result = run(SimulationConfig(simulations=200))

    assert (
        result["financial_risk_probability"]
        + result["fully_funded_probability"]
    ) == pytest.approx(1)


def test_percentile_order():
    result = run(SimulationConfig(simulations=200))

    assert (
        0 <= result["p50_shortfall"]
        <= result["p90_shortfall"]
        <= result["p95_shortfall"]
        <= result["p99_shortfall"]
        <= result["worst_shortfall"]
    )


def test_nearest_rank_percentile():
    assert empirical_percentile([0, 100, 200, 300], 0.95) == 300


def test_delay_bounds():
    result = run(SimulationConfig(simulations=200))

    assert all(
        0 <= row["transfer_delay_days"] <= 10
        for row in result["scenarios"]
    )


def test_emergency_bounds():
    result = run(SimulationConfig(simulations=200))

    assert all(
        row["emergency_cost"] == 0
        or 500 <= row["emergency_cost"] <= 5000
        for row in result["scenarios"]
    )


def test_reserve_reduces_liquidity_risk():
    config = SimulationConfig(simulations=200)

    original = run(config)
    improved = run(replace(config, additional_usd=5000))

    assert (
        improved["shortfall_probability"]
        <= original["shortfall_probability"]
    )

    assert (
        improved["p95_shortfall"]
        <= original["p95_shortfall"]
    )


def test_reserve_does_not_change_transfer_failures():
    config = SimulationConfig(simulations=200)

    original = run(config)
    improved = run(replace(config, additional_usd=5000))

    assert (
        original["transfer_failure_probability"]
        == improved["transfer_failure_probability"]
    )


def test_original_events_unchanged():
    before = tuple(PROFILE["events"])
    run(SimulationConfig(simulations=200))
    assert tuple(PROFILE["events"]) == before


@pytest.mark.parametrize("count", [0, -1, 50001])
def test_invalid_simulation_count(count):
    with pytest.raises(ValueError):
        SimulationConfig(simulations=count)


@pytest.mark.parametrize("probability", [-0.1, 1.1])
def test_invalid_emergency_probability(probability):
    with pytest.raises(ValueError):
        SimulationConfig(emergency_probability=probability)


def test_invalid_volatility():
    with pytest.raises(ValueError):
        SimulationConfig(fx_std_pct=-5)


def test_invalid_emergency_distribution():
    with pytest.raises(ValueError):
        SimulationConfig(emergency_min=6000)


def test_invalid_delay():
    with pytest.raises(ValueError):
        SimulationConfig(max_transfer_delay=-1)


def test_invalid_reserve():
    with pytest.raises(ValueError):
        SimulationConfig(additional_usd=-100)


def test_missing_emergency_event():
    with pytest.raises(ValueError):
        simulate_risk(
            1200000,
            5000,
            [],
            SimulationConfig(simulations=10)
        )
