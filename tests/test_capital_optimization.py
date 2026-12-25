"""V11.2 constrained optimization validation."""

from dataclasses import replace

import pytest

from data.demo_profiles import taiwan_student

from engine.capital_allocation import (
    CapitalAllocation,
    CapitalConstraints
)

from engine.capital_optimization import (
    generate_allocations,
    evaluate_allocation,
    optimize_capital,
    capital_pareto_frontier,
    dominates
)

from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)

from engine.cashflow import CashEvent


@pytest.fixture
def profile():
    return taiwan_student()


@pytest.fixture
def config():
    return SimulationConfig(
        simulations=200,
        seed=42
    )


@pytest.fixture
def constraints():
    return CapitalConstraints(
        minimum_home_reserve=100000,
        maximum_external_usd=5000,
        maximum_converted_usd=10000,
        maximum_advance_days=14
    )


def evaluate(profile, allocation, config, constraints):
    return evaluate_allocation(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        32,
        allocation,
        constraints,
        config,
        0.5,
        500
    )


def test_default_grid():
    assert len(generate_allocations()) == 96


def test_unique_grid():
    assert len(
        generate_allocations(
            [0, 0, 1000],
            [0, 0],
            [0, 7]
        )
    ) == 4


def test_empty_grid():
    with pytest.raises(ValueError):
        generate_allocations([], [0], [0])


def test_baseline_equivalence(profile, config, constraints):
    result = evaluate(
        profile, CapitalAllocation(),
        config, constraints
    )

    original = simulate_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )

    assert result["financial_risk_probability"] == pytest.approx(
        original["financial_risk_probability"]
    )

    assert result["expected_funding_gap"] == pytest.approx(
        original["mean_shortfall"]
    )


def test_internal_conversion(profile, config, constraints):
    r = evaluate(
        profile,
        CapitalAllocation("Conversion", 2500),
        config,
        constraints
    )

    assert r["home_after"] == 1119100
    assert r["usd_after"] == 7500
    assert r["external_usd"] == 0
    assert r["simulated"]


def test_external_capital(profile, config, constraints):
    r = evaluate(
        profile,
        CapitalAllocation("External", external_usd=2500),
        config,
        constraints
    )

    assert r["home_after"] == 1200000
    assert r["usd_after"] == 7500


def test_no_double_counting(profile, config, constraints):
    a = evaluate(
        profile,
        CapitalAllocation("External", external_usd=2500),
        config,
        constraints
    )

    b = evaluate(
        profile,
        CapitalAllocation(),
        replace(config, additional_usd=2500),
        constraints
    )

    assert a["usd_after"] == b["usd_after"]

    assert a["financial_risk_probability"] == (
        b["financial_risk_probability"]
    )

    assert a["mean_ending_usd"] == b["mean_ending_usd"]


def test_existing_funding_limit(profile, config, constraints):
    r = evaluate(
        profile,
        CapitalAllocation("External", external_usd=4000),
        replace(config, additional_usd=2000),
        constraints
    )

    assert not r["feasible"]
    assert not r["simulated"]


def test_infeasible_not_simulated(profile, config, constraints):
    r = evaluate(
        profile,
        CapitalAllocation("Excessive", 50000),
        config,
        constraints
    )

    assert not r["feasible"]
    assert not r["simulated"]
    assert not r["meets_targets"]


def test_reserve_probability(profile, config, constraints):
    r = evaluate(
        profile, CapitalAllocation(),
        config, constraints
    )

    assert 0 <= r["reserve_breach_probability"] <= 1


def test_reserve_breach_before_income():
    events = [
        CashEvent(
            "2027-01-01", "Transfer",
            "transfer", 1000, 32
        ),
        CashEvent(
            "2027-01-02", "Family income",
            "home_income", 50000
        )
    ]

    r = evaluate_allocation(
        50000, 0, events, 32,
        CapitalAllocation(),
        CapitalConstraints(
            minimum_home_reserve=30000
        ),
        SimulationConfig(
            simulations=10,
            fx_std_pct=0,
            emergency_probability=0,
            max_transfer_delay=0
        )
    )

    assert r["reserve_breach_probability"] == 1
    assert r["worst_home_balance"] == 18000
    assert r["mean_ending_home"] == 68000


def test_fees_include_conversion(profile, config, constraints):
    r = evaluate(
        profile,
        CapitalAllocation("Conversion", 2500),
        config,
        constraints
    )

    assert r["mean_total_fees_home"] == pytest.approx(
        r["conversion_fees_home"]
        + r["mean_future_transfer_fees_home"]
    )


def test_tail_risk_order(profile, config, constraints):
    r = evaluate(
        profile, CapitalAllocation(),
        config, constraints
    )

    assert r["cvar95"] >= r["var95"] - 1e-8


def test_reproducibility(profile, config, constraints):
    allocation = CapitalAllocation("Combined", 2500, 1000, 7)

    assert evaluate(
        profile, allocation, config, constraints
    ) == evaluate(
        profile, allocation, config, constraints
    )


def test_invalid_risk_target(profile, config):
    with pytest.raises(ValueError):
        evaluate_allocation(
            profile["initial_home"],
            profile["initial_usd"],
            profile["events"],
            32,
            CapitalAllocation(),
            config=config,
            risk_target=1.5
        )


def test_no_mutation(profile, config, constraints):
    original = list(profile["events"])

    evaluate(
        profile,
        CapitalAllocation("Earlier", advance_days=7),
        config,
        constraints
    )

    assert profile["events"] == original


@pytest.fixture
def optimization(profile, config, constraints):
    return optimize_capital(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        32,
        constraints,
        config,
        generate_allocations(
            [0, 2500],
            [0, 2500],
            [0, 7]
        ),
        0.5,
        500
    )


def test_candidate_count(optimization):
    assert optimization["candidate_count"] == 8


def test_count_identity(optimization):
    assert (
        optimization["feasible_count"]
        + optimization["infeasible_count"]
        == optimization["candidate_count"]
    )


def test_trajectory_count(optimization):
    assert optimization["reported_trajectories"] == (
        optimization["feasible_count"] * 200
    )


def test_baseline_reduction(optimization):
    assert optimization["baseline"]["risk_reduction_pp"] == 0


def test_lowest_risk(optimization):
    best = optimization["lowest_risk_strategy"]

    assert best["financial_risk_probability"] == min(
        r["financial_risk_probability"]
        for r in optimization["results"]
        if r["simulated"]
    )


def test_pareto_non_dominance(optimization):
    frontier = optimization["pareto_frontier"]

    assert frontier

    for candidate in frontier:
        assert not any(
            dominates(other, candidate)
            for other in optimization["results"]
            if other["simulated"]
        )


def test_target_selection(optimization):
    qualifying = [
        r for r in optimization["results"]
        if r["meets_targets"]
    ]

    if qualifying:
        selected = optimization["minimum_funding_strategy"]

        assert selected["meets_targets"]

        assert selected["external_usd"] == min(
            r["external_usd"] for r in qualifying
        )

    else:
        assert optimization["minimum_funding_strategy"] is None
        assert not optimization["target_achievable"]


def test_unachievable_target(profile, config):
    r = optimize_capital(
        0, 0, profile["events"], 32,
        config=config,
        allocations=[CapitalAllocation()],
        risk_target=0
    )

    assert not r["target_achievable"]
    assert r["minimum_external_usd"] is None


def test_all_infeasible(profile, config):
    r = optimize_capital(
        0, 0, profile["events"], 32,
        constraints=CapitalConstraints(
            minimum_home_reserve=100000
        ),
        config=config,
        allocations=[CapitalAllocation()]
    )

    assert r["feasible_count"] == 0
    assert r["lowest_risk_strategy"] is None
    assert r["pareto_frontier"] == []


def test_empty_frontier():
    assert capital_pareto_frontier([]) == []
