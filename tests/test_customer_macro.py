"""Tests for BorderWise V9.3 customer macro intelligence."""

from copy import deepcopy

import pytest

from data.customer_profiles import customer_portfolio

from engine.customer_macro import (
    evaluate_customer_macro,
    evaluate_macro_portfolio
)


@pytest.fixture(scope="module")
def customers():
    return customer_portfolio()


@pytest.fixture(scope="module")
def portfolio(customers):

    return evaluate_macro_portfolio(
        customers,
        simulations=1000,
        seed=42
    )


def test_customer_count(portfolio):
    assert portfolio["customer_count"] == 6


def test_scenario_count(portfolio):
    assert portfolio["scenario_count"] == 9


def test_combination_count(portfolio):
    assert portfolio["combination_count"] == 54


def test_trajectory_accounting(portfolio):
    assert portfolio["reported_trajectories"] == 54000


def test_unique_combinations(portfolio):

    pairs = {
        (row["customer_id"], row["scenario_id"])
        for row in portfolio["matrix"]
    }

    assert len(pairs) == 54


def test_probability_bounds(portfolio):

    for row in portfolio["matrix"]:

        assert (
            0 <= row["financial_risk_probability"] <= 1
        )


def test_tail_risk_consistency(portfolio):

    for row in portfolio["matrix"]:

        assert row["cvar95"] >= row["var95"] - 1e-8


def test_resilience_bounds(portfolio):

    for row in portfolio["customers"]:

        assert 0 <= row["resilience_score"] <= 100


def test_resilience_formula(portfolio):

    for row in portfolio["customers"]:

        assert row["resilience_score"] == pytest.approx(
            100 * row["safe_scenario_count"] / 9
        )


def test_worst_risk_not_below_baseline(portfolio):

    for row in portfolio["customers"]:

        assert row["worst_risk"] >= row["baseline_risk"]


def test_worst_tail_consistency(portfolio):

    for row in portfolio["customers"]:

        assert (
            row["maximum_cvar95"]
            >= row["baseline_cvar95"] - 1e-8
        )


def test_scenario_summary_count(portfolio):
    assert len(portfolio["scenario_summary"]) == 9


def test_scenario_summary_mean(portfolio):

    for summary in portfolio["scenario_summary"]:

        rows = [
            row for row in portfolio["matrix"]
            if row["scenario_id"] == summary["scenario_id"]
        ]

        expected = sum(
            row["financial_risk_probability"]
            for row in rows
        ) / 6

        assert summary[
            "equal_weight_mean_risk"
        ] == pytest.approx(expected)


def test_baseline_portfolio_mean(portfolio):

    expected = sum(
        row["baseline_risk"]
        for row in portfolio["customers"]
    ) / 6

    assert portfolio[
        "equal_weight_baseline_risk"
    ] == pytest.approx(expected)


def test_reference_customer(customers):

    result = evaluate_customer_macro(
        customers[0],
        simulations=10000,
        seed=42
    )

    assert result["baseline_risk"] == pytest.approx(
        0.6936
    )


def test_reference_banking_disruption(portfolio):

    row = next(
        row for row in portfolio["matrix"]
        if row["customer_id"] == "CUS-001"
        and row["scenario_id"] == "MAC-004"
    )

    assert row["financial_risk_probability"] == 1


def test_reference_severe_crisis(portfolio):

    row = next(
        row for row in portfolio["matrix"]
        if row["customer_id"] == "CUS-001"
        and row["scenario_id"] == "MAC-007"
    )

    assert row["financial_risk_probability"] == 1


def test_income_shock_without_exposure(portfolio):

    for row in portfolio["matrix"]:

        if row["scenario_id"] == "MAC-005":

            assert row["affected_funding_events"] == 0
            assert row["risk_change_pp"] == 0


def test_reproducibility(customers):

    first = evaluate_customer_macro(
        customers[0], simulations=100, seed=42
    )

    second = evaluate_customer_macro(
        customers[0], simulations=100, seed=42
    )

    assert first == second


def test_no_mutation(customers):

    snapshot = deepcopy(customers)

    evaluate_macro_portfolio(
        customers, simulations=100
    )

    assert customers == snapshot


def test_empty_portfolio():

    with pytest.raises(ValueError):
        evaluate_macro_portfolio([])


def test_duplicate_customers(customers):

    with pytest.raises(ValueError):

        evaluate_macro_portfolio(
            [customers[0], customers[0]],
            simulations=100
        )


@pytest.mark.parametrize(
    "threshold",
    [-0.01, 1.01, float("nan"), float("inf")]
)
def test_invalid_threshold(customers, threshold):

    with pytest.raises(ValueError):

        evaluate_customer_macro(
            customers[0],
            simulations=100,
            risk_threshold=threshold
        )


def test_threshold_zero(customers):

    result = evaluate_customer_macro(
        customers[0],
        simulations=100,
        risk_threshold=0
    )

    expected = sum(
        row["financial_risk_probability"] == 0
        for row in result["scenarios"]
    )

    assert result["safe_scenario_count"] == expected


def test_threshold_one(customers):

    result = evaluate_customer_macro(
        customers[0],
        simulations=100,
        risk_threshold=1
    )

    assert result["resilience_score"] == 100


def test_worst_adverse_scenario(portfolio):

    for row in portfolio["customers"]:

        assert row["worst_adverse_scenario"] not in (
            "Baseline",
            "Favorable currency movement"
        )


def test_threshold_counts(portfolio):

    for row in portfolio["scenario_summary"]:

        assert 0 <= row["customers_above_threshold"] <= 6

        assert (
            0 <= row["customers_with_all_draws_at_risk"] <= 6
        )
