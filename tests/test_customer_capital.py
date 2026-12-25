"""V11.3 customer capital research validation."""

import pytest

from data.customer_profiles import customer_portfolio

from engine.capital_optimization import generate_allocations

from engine.customer_capital import (
    evaluate_customer_capital,
    evaluate_capital_portfolio
)


@pytest.fixture(scope="module")
def customers():
    return customer_portfolio()


@pytest.fixture(scope="module")
def allocations():
    return generate_allocations(
        [0, 2500],
        [0, 2500],
        [0, 7]
    )


@pytest.fixture(scope="module")
def portfolio(customers, allocations):
    return evaluate_capital_portfolio(
        customers,
        simulations=100,
        seed=42,
        allocations=allocations
    )


def test_customer_count(portfolio):
    assert portfolio["customer_count"] == 6


def test_candidate_count(portfolio):
    assert portfolio["candidate_count"] == 48


def test_trajectory_identity(portfolio):
    assert portfolio["reported_trajectories"] == (
        portfolio["feasible_count"] * 100
    )


def test_structural_count(portfolio):
    assert portfolio["structurally_underfunded_customers"] == 1


def test_structural_diagnosis(portfolio):
    row = portfolio["customers"][-1]
    assert row["diagnosis"] == "Structural funding deficit"


def test_structural_gap(portfolio):
    row = portfolio["customers"][-1]

    assert row["structural_assessment"][
        "structural_gap_lower_bound"
    ] == pytest.approx(10123.52941176)


def test_currency_normalized_reserve(portfolio):
    for row in portfolio["customers"]:
        assert row["minimum_home_reserve"] == pytest.approx(
            row["reference_rate"] * 3125
        )


def test_baseline_retained(portfolio):
    for row in portfolio["customers"]:
        assert row["baseline"]["converted_usd"] == 0
        assert row["baseline"]["advance_days"] == 0


def test_optimization_never_worse_than_baseline(portfolio):
    for row in portfolio["customers"]:
        if row["baseline_risk"] is not None:
            assert row["lowest_risk"] <= row["baseline_risk"]


def test_portfolio_risk_identity(portfolio):
    comparable = [
        r for r in portfolio["customers"]
        if r["baseline_risk"] is not None
        and r["lowest_risk"] is not None
    ]

    expected = sum(
        r["baseline_risk"] for r in comparable
    ) / len(comparable)

    assert portfolio["equal_weight_baseline_risk"] == pytest.approx(
        expected
    )


def test_target_count(portfolio):
    assert portfolio["customers_meeting_targets"] == sum(
        r["target_achievable"]
        for r in portfolio["customers"]
    )


def test_zero_external_target_count(portfolio):
    assert (
        portfolio["customers_meeting_targets_without_external"]
        <= portfolio["customers_meeting_targets"]
    )


def test_target_selection(portfolio):
    for row in portfolio["customers"]:
        selected = row["minimum_funding_strategy"]

        if selected is not None:
            assert selected["meets_targets"]
            assert selected["financial_risk_probability"] <= 0.05
            assert selected["reserve_breach_probability"] <= 0.05
        else:
            assert not row["target_achievable"]


def test_internal_only_selection(portfolio):
    for row in portfolio["customers"]:
        selected = row["best_internal_only_strategy"]

        if selected is not None:
            assert selected["external_usd"] == 0


def test_pareto_count(portfolio):
    for row in portfolio["customers"]:
        assert row["pareto_count"] <= row["feasible_count"]


def test_reproducibility(customers, allocations):
    a = evaluate_customer_capital(
        customers[0], simulations=100,
        allocations=allocations
    )

    b = evaluate_customer_capital(
        customers[0], simulations=100,
        allocations=allocations
    )

    assert a == b


def test_empty_portfolio():
    with pytest.raises(ValueError):
        evaluate_capital_portfolio([])


def test_duplicate_customers(customers):
    with pytest.raises(ValueError):
        evaluate_capital_portfolio(
            [customers[0], customers[0]]
        )


def test_invalid_reserve(customers):
    with pytest.raises(ValueError):
        evaluate_customer_capital(
            customers[0], reserve_usd=-1
        )


def test_no_mutation(customers, allocations):
    original = tuple(customers[0]["events"])

    evaluate_customer_capital(
        customers[0],
        simulations=100,
        allocations=allocations
    )

    assert tuple(customers[0]["events"]) == original
