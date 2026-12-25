"""BorderWise V12.2 affordability validation."""

from dataclasses import replace

import pytest

from engine.loan_math import LoanTerms

from engine.education_financing import (
    RepaymentProfile,
    repayment_capacity,
    maximum_affordable_principal,
    assess_financing,
    size_loan_for_funding,
    stress_repayment,
    financing_stress_test,
    financing_adjusted_npv
)


@pytest.fixture
def profile():
    return RepaymentProfile()


@pytest.fixture
def terms():
    return LoanTerms(30000, 0.06, 120)


@pytest.fixture
def result(profile, terms):
    return assess_financing(30000, terms, profile)


def test_gross_income(profile):
    assert repayment_capacity(profile)[
        "monthly_gross_income"
    ] == 5000


def test_net_income(profile):
    assert repayment_capacity(profile)[
        "monthly_net_income"
    ] == 4000


def test_cashflow_capacity(profile):
    assert repayment_capacity(profile)[
        "cashflow_capacity"
    ] == 800


def test_debt_capacity(profile):
    assert repayment_capacity(profile)[
        "debt_ratio_capacity"
    ] == 550


def test_maximum_payment(profile):
    assert repayment_capacity(profile)[
        "maximum_monthly_loan_payment"
    ] == 550


def test_binding_constraint(profile):
    assert repayment_capacity(profile)[
        "binding_constraint"
    ] == "Debt-to-income threshold"


def test_baseline_affordable(result):
    assert result["affordable"]


def test_funding_sufficient(result):
    assert result["funding_sufficient"]


def test_baseline_status(result):
    assert result["status"] == "MODELED TARGETS MET"


def test_monthly_surplus(result):
    assert result["monthly_surplus"] == pytest.approx(
        466.9385, abs=0.001
    )


def test_debt_ratio(result):
    assert result["debt_to_income"] == pytest.approx(
        (200 + 333.0615) / 5000,
        abs=1e-6
    )


def test_maximum_principal(profile, terms):

    principal = maximum_affordable_principal(
        terms, profile
    )

    result = assess_financing(
        principal,
        replace(terms, principal=principal),
        profile
    )

    assert result["affordable"]

    assert result["peak_monthly_payment"] == pytest.approx(
        550, abs=1e-7
    )


def test_above_maximum_principal(profile, terms):

    principal = maximum_affordable_principal(
        terms, profile
    ) + 100

    result = assess_financing(
        principal,
        replace(terms, principal=principal),
        profile
    )

    assert not result["affordable"]


def test_insufficient_funding(profile, terms):

    result = assess_financing(40000, terms, profile)

    assert result["remaining_funding_gap"] == 10000

    assert result["status"] == "INSUFFICIENT NET FUNDING"


def test_unaffordable_loan(profile, terms):

    result = assess_financing(
        100000,
        replace(terms, principal=100000),
        profile
    )

    assert not result["affordable"]

    assert result["status"] == (
        "REPAYMENT CAPACITY EXCEEDED"
    )


def test_both_constraints_fail(profile, terms):

    result = assess_financing(
        150000,
        replace(terms, principal=100000),
        profile
    )

    assert result["status"] == (
        "FUNDING AND AFFORDABILITY GAP"
    )


def test_fee_adjusted_funding(profile, terms):

    sized = size_loan_for_funding(
        10000,
        replace(terms, origination_fee_pct=2)
    )

    result = assess_financing(10000, sized, profile)

    assert result["net_proceeds"] == pytest.approx(10000)

    assert result["funding_sufficient"]


def test_fee_without_gross_up(profile, terms):

    result = assess_financing(
        30000,
        replace(terms, origination_fee_pct=2),
        profile
    )

    assert result["remaining_funding_gap"] == 600


def test_zero_income(profile, terms):

    result = assess_financing(
        30000,
        terms,
        replace(profile, annual_gross_income=0)
    )

    assert result["debt_to_income"] is None
    assert not result["affordable"]
    assert result["maximum_affordable_principal"] == 0


def test_zero_loan(profile, terms):

    result = assess_financing(
        0,
        replace(terms, principal=0),
        profile
    )

    assert result["affordable"]
    assert result["peak_monthly_payment"] == 0


def test_existing_budget_deficit(profile, terms):

    result = assess_financing(
        0,
        replace(terms, principal=0),
        replace(profile, monthly_living_expenses=6000)
    )

    assert not result["affordable"]


def test_extra_payment_reduces_capacity(profile, terms):

    assert maximum_affordable_principal(
        replace(terms, extra_monthly_payment=100),
        profile
    ) < maximum_affordable_principal(terms, profile)


def test_capitalized_grace_reduces_capacity(profile, terms):

    assert maximum_affordable_principal(
        replace(terms, grace_months=24),
        profile
    ) < maximum_affordable_principal(terms, profile)


def test_income_stress(profile, terms, result):

    stressed = stress_repayment(
        30000, terms, profile,
        income_shock_pct=-20
    )

    assert stressed["monthly_surplus"] < (
        result["monthly_surplus"]
    )

    assert not stressed["affordable"]


def test_expense_stress(profile, terms, result):

    stressed = stress_repayment(
        30000, terms, profile,
        expense_shock_pct=20
    )

    assert stressed["monthly_surplus"] == pytest.approx(
        result["monthly_surplus"] - 500
    )


def test_combined_stress(profile, terms):

    result = stress_repayment(
        30000, terms, profile,
        income_shock_pct=-20,
        expense_shock_pct=20
    )

    assert not result["affordable"]
    assert result["monthly_surplus"] < 0


def test_stress_scenario_count(profile, terms):

    assert len(financing_stress_test(
        30000, terms, profile
    )) == 8


def test_stress_does_not_mutate(profile, terms):

    stress_repayment(
        30000, terms, profile,
        income_shock_pct=-30
    )

    assert profile.annual_gross_income == 60000


def test_zero_discount_financing_npv(terms):

    result = financing_adjusted_npv(
        100000, terms, annual_discount_rate=0
    )

    assert result["financing_npv"] == pytest.approx(
        -9967.38, abs=0.02
    )


def test_zero_interest_financing_npv():

    result = financing_adjusted_npv(
        100000,
        LoanTerms(30000, 0, 120),
        annual_discount_rate=0
    )

    assert result["financing_adjusted_npv"] == (
        pytest.approx(100000)
    )


def test_financing_npv_identity(terms):

    result = financing_adjusted_npv(100000, terms)

    assert result["financing_adjusted_npv"] == (
        pytest.approx(
            100000 + result["financing_npv"]
        )
    )


def test_fee_reduces_financing_npv(terms):

    base = financing_adjusted_npv(100000, terms)

    fee = financing_adjusted_npv(
        100000,
        replace(terms, origination_fee_pct=2)
    )

    assert fee["financing_npv"] == pytest.approx(
        base["financing_npv"] - 600
    )


def test_disbursement_timing(terms):

    base = financing_adjusted_npv(100000, terms)

    later = financing_adjusted_npv(
        100000, terms,
        disbursement_month=12
    )

    assert later["financing_npv"] == pytest.approx(
        base["financing_npv"] / 1.05
    )


@pytest.mark.parametrize("changes", [
    {"annual_gross_income": -1},
    {"effective_tax_rate": 1.1},
    {"effective_tax_rate": -0.1},
    {"monthly_living_expenses": -1},
    {"existing_monthly_debt": -1},
    {"monthly_savings_target": -1},
    {"maximum_debt_to_income": 1.1},
    {"annual_gross_income": float("nan")}
])
def test_invalid_profile(profile, changes):

    with pytest.raises(ValueError):
        replace(profile, **changes)


def test_invalid_income_shock(profile, terms):

    with pytest.raises(ValueError):
        stress_repayment(
            30000, terms, profile,
            income_shock_pct=-101
        )


def test_invalid_discount_rate(terms):

    with pytest.raises(ValueError):
        financing_adjusted_npv(
            100000, terms,
            annual_discount_rate=-1
        )
