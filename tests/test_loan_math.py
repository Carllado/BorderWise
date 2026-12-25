"""BorderWise V12.1 loan mathematics validation."""

from dataclasses import replace

import pytest

from engine.loan_math import (
    LoanTerms,
    monthly_payment,
    amortization_schedule,
    analyze_loan,
    principal_for_net_funding
)


@pytest.fixture
def terms():
    return LoanTerms(30000, 0.06, 120)


@pytest.fixture
def baseline(terms):
    return analyze_loan(terms)


def test_reference_monthly_payment(terms):
    assert monthly_payment(
        terms.principal,
        terms.annual_rate,
        terms.repayment_months
    ) == pytest.approx(333.0615, abs=0.001)


def test_zero_interest_payment():
    assert monthly_payment(12000, 0, 120) == 100


def test_zero_principal_payment():
    assert monthly_payment(0, 0.06, 120) == 0


def test_reference_total_interest(baseline):
    assert baseline["total_interest"] == pytest.approx(
        9967.38, abs=0.02
    )


def test_reference_total_repayment(baseline):
    assert baseline["total_repayment"] == pytest.approx(
        39967.38, abs=0.02
    )


def test_reference_schedule_length(baseline):
    assert len(baseline["schedule"]) == 120


def test_final_balance(baseline):
    assert baseline["ending_balance"] == pytest.approx(0)


def test_first_month_interest(baseline):
    assert baseline["schedule"][0][
        "interest_accrued"
    ] == pytest.approx(150)


def test_first_month_principal(baseline):
    assert baseline["schedule"][0][
        "principal_paid"
    ] == pytest.approx(183.0615, abs=0.001)


def test_balance_decreases(baseline):
    for row in baseline["schedule"]:
        assert (
            row["closing_balance"]
            <= row["opening_balance"]
        )


def test_balance_continuity(baseline):
    rows = baseline["schedule"]

    for previous, current in zip(rows, rows[1:]):
        assert previous["closing_balance"] == pytest.approx(
            current["opening_balance"]
        )


def test_principal_accounting(baseline):
    assert baseline[
        "principal_accounting_error"
    ] == pytest.approx(0, abs=1e-7)


def test_payment_accounting(baseline):
    assert baseline[
        "payment_accounting_error"
    ] == pytest.approx(0, abs=1e-7)


def test_financing_accounting(baseline):
    assert baseline[
        "financing_accounting_error"
    ] == pytest.approx(0, abs=1e-7)


def test_capitalized_grace(terms):
    result = analyze_loan(
        replace(terms, grace_months=12)
    )

    expected = 30000 * (1.005 ** 12)

    assert result[
        "repayment_principal"
    ] == pytest.approx(expected)


def test_capitalized_grace_no_payments(terms):
    result = analyze_loan(
        replace(terms, grace_months=12)
    )

    assert result["grace_payments"] == 0
    assert result["capitalized_interest"] > 0


def test_capitalized_grace_cost(terms, baseline):
    result = analyze_loan(
        replace(terms, grace_months=12)
    )

    assert (
        result["total_interest"]
        > baseline["total_interest"]
    )


def test_interest_only_grace(terms):
    result = analyze_loan(
        replace(
            terms,
            grace_months=12,
            grace_mode="interest_only"
        )
    )

    assert result["grace_payments"] == pytest.approx(1800)
    assert result["repayment_principal"] == 30000
    assert result["capitalized_interest"] == 0


def test_interest_free_grace(terms, baseline):
    result = analyze_loan(
        replace(
            terms,
            grace_months=12,
            grace_mode="interest_free"
        )
    )

    assert result["grace_interest"] == 0

    assert result["total_interest"] == pytest.approx(
        baseline["total_interest"]
    )


def test_grace_duration(terms):
    result = analyze_loan(
        replace(terms, grace_months=12)
    )

    assert result["total_duration_months"] == 132


def test_extra_payment_reduces_term(terms):
    result = analyze_loan(
        replace(terms, extra_monthly_payment=100)
    )

    assert result["actual_repayment_months"] < 120


def test_extra_payment_reduces_interest(terms, baseline):
    result = analyze_loan(
        replace(terms, extra_monthly_payment=100)
    )

    assert (
        result["total_interest"]
        < baseline["total_interest"]
    )


def test_extra_payment_savings(terms):
    result = analyze_loan(
        replace(terms, extra_monthly_payment=100)
    )

    assert result["months_saved"] == (
        120 - result["actual_repayment_months"]
    )


def test_extra_payment_no_overpayment(terms):
    result = analyze_loan(
        replace(terms, extra_monthly_payment=100000)
    )

    assert result["actual_repayment_months"] == 1

    assert result["total_repayment"] == pytest.approx(
        30150
    )


def test_origination_fee(terms):
    result = analyze_loan(
        replace(terms, origination_fee_pct=2)
    )

    assert result["origination_fee"] == 600
    assert result["net_proceeds"] == 29400


def test_fee_does_not_change_payment(terms, baseline):
    result = analyze_loan(
        replace(terms, origination_fee_pct=2)
    )

    assert result[
        "required_monthly_payment"
    ] == pytest.approx(
        baseline["required_monthly_payment"]
    )


def test_fee_increases_financing_cost(terms, baseline):
    result = analyze_loan(
        replace(terms, origination_fee_pct=2)
    )

    assert result["total_financing_cost"] == pytest.approx(
        baseline["total_financing_cost"] + 600
    )


def test_gross_principal_for_net_funding():
    principal = principal_for_net_funding(10000, 2)

    assert principal * 0.98 == pytest.approx(10000)


def test_zero_principal_schedule():
    result = analyze_loan(LoanTerms(0, 0.06, 120))

    assert result["schedule"] == []
    assert result["total_financing_cost"] == 0
    assert result["months_saved"] == 0


def test_zero_interest_total():
    result = analyze_loan(LoanTerms(12000, 0, 120))

    assert result["total_interest"] == 0
    assert result["total_repayment"] == pytest.approx(12000)


def test_tiny_interest_rate():
    payment = monthly_payment(12000, 1e-12, 120)

    assert payment == pytest.approx(100, abs=1e-6)


def test_one_month_loan():
    result = analyze_loan(LoanTerms(1000, 0.12, 1))

    assert result["total_repayment"] == pytest.approx(1010)


def test_longer_term_lower_payment():
    assert monthly_payment(30000, 0.06, 240) < (
        monthly_payment(30000, 0.06, 120)
    )


def test_longer_term_higher_interest():
    short = analyze_loan(LoanTerms(30000, 0.06, 120))
    long = analyze_loan(LoanTerms(30000, 0.06, 240))

    assert long["total_interest"] > short["total_interest"]


def test_higher_rate_higher_payment():
    assert monthly_payment(30000, 0.08, 120) > (
        monthly_payment(30000, 0.06, 120)
    )


@pytest.mark.parametrize("changes", [
    {"principal": -1},
    {"principal": float("nan")},
    {"principal": float("inf")},
    {"annual_rate": -0.01},
    {"annual_rate": 6},
    {"repayment_months": 0},
    {"repayment_months": 12.5},
    {"repayment_months": True},
    {"grace_months": -1},
    {"grace_mode": "invalid"},
    {"origination_fee_pct": -1},
    {"origination_fee_pct": 100},
    {"extra_monthly_payment": -1},
])
def test_invalid_terms(terms, changes):
    with pytest.raises(ValueError):
        replace(terms, **changes)


@pytest.mark.parametrize("mode", [
    "capitalized",
    "interest_only",
    "interest_free"
])
def test_combined_accounting(terms, mode):
    result = analyze_loan(
        replace(
            terms,
            grace_months=24,
            grace_mode=mode,
            origination_fee_pct=3,
            extra_monthly_payment=150
        )
    )

    for key in [
        "principal_accounting_error",
        "payment_accounting_error",
        "financing_accounting_error"
    ]:
        assert result[key] == pytest.approx(
            0, abs=1e-7
        )


def test_reproducibility(terms):
    assert analyze_loan(terms) == analyze_loan(terms)


def test_schedule_consistency(terms):
    assert amortization_schedule(terms) == (
        analyze_loan(terms)["schedule"]
    )
