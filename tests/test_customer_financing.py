"""BorderWise V12.3 customer financing validation."""

import pytest

from data.customer_profiles import customer_portfolio

from engine.customer_financing import (
    financing_alternatives,
    evaluate_customer_financing,
    evaluate_financing_portfolio
)


@pytest.fixture(scope="module")
def portfolio():
    return evaluate_financing_portfolio()


@pytest.fixture(scope="module")
def structural_customer(portfolio):
    return next(
        row for row in portfolio["customers"]
        if row["customer_id"] == "CUS-006"
    )


def test_alternative_count():
    assert len(financing_alternatives()) == 8


def test_unique_alternative_ids():

    ids = [
        row[0] for row in financing_alternatives()
    ]

    assert len(ids) == len(set(ids))


def test_customer_count(portfolio):
    assert portfolio["customer_count"] == 6


def test_income_count(portfolio):
    assert portfolio["income_scenario_count"] == 4


def test_combination_count(portfolio):
    assert portfolio["combination_count"] == 192


def test_evaluation_count(portfolio):
    assert portfolio["evaluation_count"] == 1536


def test_selection_count(portfolio):
    assert portfolio["customer_income_cases"] == 24


def test_structural_customer_count(portfolio):
    assert portfolio[
        "structurally_underfunded_customers"
    ] == 1


def test_structural_gap(structural_customer):

    assert structural_customer[
        "structural_assessment"
    ]["structural_gap_lower_bound"] == pytest.approx(
        10123.52941176
    )


def test_no_unnecessary_borrowing(portfolio):

    for row in portfolio["rows"]:

        if not row["borrowing_required"]:

            assert row["gross_principal"] == 0
            assert row["net_proceeds"] == 0
            assert row["total_financing_cost"] == 0


def test_no_borrowing_leaves_structural_gap(
    structural_customer
):

    for row in structural_customer["rows"]:

        if row["financing_id"] == "FIN-000":

            assert not row["funding_sufficient"]

            assert row["remaining_funding_gap"] == (
                pytest.approx(
                    row["structural_gap_lower_bound"]
                )
            )


def test_fee_adjusted_proceeds(structural_customer):

    for row in structural_customer["rows"]:

        if row["financing_id"] != "FIN-000":

            assert row["net_proceeds"] == pytest.approx(
                row["structural_gap_lower_bound"]
            )


def test_financing_accounting(portfolio):

    for row in portfolio["rows"]:

        assert row["total_repayment"] == pytest.approx(
            row["net_proceeds"]
            + row["total_financing_cost"],
            abs=1e-6
        )


def test_resilience_bounds(portfolio):

    assert all(
        0 <= row["resilience_score"] <= 100
        for row in portfolio["rows"]
    )


def test_resilience_identity(portfolio):

    for row in portfolio["rows"]:

        assert row["resilience_score"] == (
            100 * row["stress_scenarios_passed"]
            / row["stress_scenarios"]
        )


def test_selection_feasibility(portfolio):

    for selection in portfolio["selections"]:

        selected = selection["selected_financing"]

        if selected is not None:

            assert selected["targets_met"]
            assert selected["affordable"]
            assert selected["funding_sufficient"]


def test_no_unnecessary_selected_loan(portfolio):

    for selection in portfolio["selections"]:

        row = selection["selected_financing"]

        if row and not row["borrowing_required"]:

            assert row["financing_id"] == "FIN-000"


def test_lower_income_case(structural_customer):

    row = next(
        row for row in structural_customer["rows"]
        if row["annual_income"] == 30000
        and row["financing_id"] == "FIN-001"
    )

    assert not row["affordable"]


def test_higher_income_case(structural_customer):

    row = next(
        row for row in structural_customer["rows"]
        if row["annual_income"] == 80000
        and row["financing_id"] == "FIN-001"
    )

    assert row["targets_met"]


def test_extended_repayment_tradeoff(
    structural_customer
):

    rows = {
        row["financing_id"]: row
        for row in structural_customer["rows"]
        if row["annual_income"] == 60000
    }

    assert rows["FIN-004"]["monthly_payment"] < (
        rows["FIN-001"]["monthly_payment"]
    )

    assert rows["FIN-004"]["total_financing_cost"] > (
        rows["FIN-001"]["total_financing_cost"]
    )


def test_lower_rate_reduces_cost(
    structural_customer
):

    rows = {
        row["financing_id"]: row
        for row in structural_customer["rows"]
        if row["annual_income"] == 60000
    }

    assert rows["FIN-002"]["total_financing_cost"] < (
        rows["FIN-001"]["total_financing_cost"]
    )


def test_baseline_count(portfolio):

    assert portfolio[
        "baseline_feasible_combinations"
    ] == sum(
        row["targets_met"]
        for row in portfolio["rows"]
    )


def test_reproducibility():

    customer = customer_portfolio()[0]

    first = evaluate_customer_financing(
        customer, salaries=(60000,)
    )

    second = evaluate_customer_financing(
        customer, salaries=(60000,)
    )

    assert first == second


def test_empty_portfolio():

    with pytest.raises(ValueError):

        evaluate_financing_portfolio(customers=[])


def test_duplicate_customer():

    customer = customer_portfolio()[0]

    with pytest.raises(ValueError):

        evaluate_financing_portfolio(
            customers=[customer, customer]
        )


def test_empty_income_scenarios():

    with pytest.raises(ValueError):

        evaluate_customer_financing(
            customer_portfolio()[0],
            salaries=()
        )


def test_duplicate_income_scenarios():

    with pytest.raises(ValueError):

        evaluate_customer_financing(
            customer_portfolio()[0],
            salaries=(60000, 60000)
        )
