"""V11.1 capital accounting validation."""

import pytest

from engine.capital_allocation import (
    CapitalAllocation,
    CapitalConstraints,
    allocate_capital,
    maximum_affordable_conversion,
    structural_funding_assessment
)

from engine.cashflow import CashEvent
from data.demo_profiles import taiwan_student
from data.customer_profiles import customer_portfolio


@pytest.fixture
def constraints():
    return CapitalConstraints(
        minimum_home_reserve=100000,
        maximum_external_usd=5000,
        maximum_converted_usd=10000,
        maximum_advance_days=14
    )


@pytest.fixture
def converted(constraints):
    return allocate_capital(
        1200000, 5000, 32,
        CapitalAllocation("Conversion", 2500),
        constraints,
        markup_pct=0.5,
        fixed_fee=500
    )


def test_baseline():
    r = allocate_capital(1200000, 5000, 32)
    assert r["home_after"] == 1200000
    assert r["usd_after"] == 5000
    assert r["feasible"]


def test_zero_conversion_no_fee():
    r = allocate_capital(
        1200000, 5000, 32,
        fixed_fee=500
    )
    assert r["conversion_fees_home"] == 0


def test_conversion_principal(converted):
    assert converted["conversion_principal_home"] == 80000


def test_conversion_fees(converted):
    assert converted["conversion_fees_home"] == 900


def test_conversion_cost(converted):
    assert converted["conversion_cost_home"] == 80900


def test_home_balance(converted):
    assert converted["home_after"] == 1119100


def test_usd_balance(converted):
    assert converted["usd_after"] == 7500


def test_no_external_capital(converted):
    assert converted["external_usd"] == 0


def test_conversion_feasible(converted):
    assert converted["feasible"]


def test_wealth_identity(converted):
    assert (
        converted["wealth_after_usd"]
        - converted["wealth_before_usd"]
    ) == pytest.approx(-28.125)


def test_external_injection(constraints):
    r = allocate_capital(
        1200000, 5000, 32,
        CapitalAllocation("External", external_usd=2500),
        constraints
    )

    assert r["home_after"] == 1200000
    assert r["usd_after"] == 7500
    assert r["wealth_change_usd"] == 2500
    assert r["feasible"]


def test_combined_accounting(constraints):
    r = allocate_capital(
        1200000, 5000, 32,
        CapitalAllocation("Combined", 2500, 1000, 7),
        constraints,
        0.5, 500
    )

    assert r["usd_after"] == 8500

    assert r["wealth_change_usd"] == pytest.approx(
        1000 - 900 / 32
    )


def test_insufficient_capital():
    r = allocate_capital(
        1000, 0, 32,
        CapitalAllocation("Excess", 1000)
    )

    assert not r["feasible"]
    assert "Insufficient home capital" in r["violations"]


def test_minimum_reserve(constraints):
    r = allocate_capital(
        150000, 5000, 32,
        CapitalAllocation("Conversion", 2500),
        constraints
    )

    assert not r["feasible"]
    assert "Minimum home reserve violated" in r["violations"]


def test_external_limit():
    r = allocate_capital(
        1200000, 5000, 32,
        CapitalAllocation("External", external_usd=1000)
    )

    assert not r["feasible"]
    assert "External funding limit exceeded" in r["violations"]


def test_conversion_limit(constraints):
    r = allocate_capital(
        1200000, 5000, 32,
        CapitalAllocation("Conversion", 11000),
        constraints
    )

    assert not r["feasible"]
    assert "Conversion limit exceeded" in r["violations"]


def test_timing_limit(constraints):
    r = allocate_capital(
        1200000, 5000, 32,
        CapitalAllocation("Earlier", advance_days=15),
        constraints
    )

    assert not r["feasible"]
    assert "Transfer timing limit exceeded" in r["violations"]


def test_maximum_conversion():
    result = maximum_affordable_conversion(
        1200000, 32, 100000, 0.5, 500
    )

    assert result == pytest.approx(
        1099500 / 32.16
    )


def test_maximum_conversion_identity():
    amount = maximum_affordable_conversion(
        1200000, 32, 100000, 0.5, 500
    )

    r = allocate_capital(
        1200000, 5000, 32,
        CapitalAllocation("Maximum", amount),
        CapitalConstraints(
            minimum_home_reserve=100000,
            maximum_converted_usd=100000
        ),
        0.5, 500
    )

    assert r["home_after"] == pytest.approx(100000)
    assert r["feasible"]


def test_no_available_conversion():
    assert maximum_affordable_conversion(
        100000, 32, 100000
    ) == 0


def test_fee_exceeds_available():
    assert maximum_affordable_conversion(
        100, 32, 0, 0, 500
    ) == 0


@pytest.mark.parametrize("value", [
    -1, float("inf"), float("nan")
])
def test_invalid_conversion(value):
    with pytest.raises(ValueError):
        CapitalAllocation("Invalid", value)


def test_invalid_advance():
    with pytest.raises(ValueError):
        CapitalAllocation("Invalid", advance_days=91)


def test_invalid_constraints():
    with pytest.raises(ValueError):
        CapitalConstraints(maximum_external_usd=-1)


def test_reference_structural_assessment():
    p = taiwan_student()

    r = structural_funding_assessment(
        p["initial_home"],
        p["initial_usd"],
        p["events"]
    )

    assert r["aggregate_usd_upper_bound"] == 42500
    assert r["base_obligations_usd"] == 33300
    assert not r["structural_deficit"]
    assert r["diagnosis"] == "Neutral schedule funded"


def test_structurally_underfunded_customer():
    p = customer_portfolio()[-1]

    r = structural_funding_assessment(
        p["initial_home"],
        p["initial_usd"],
        p["events"]
    )

    assert r["structural_deficit"]
    assert r["structural_gap_lower_bound"] == pytest.approx(
        33300 - 2000 - 1800000 / 85
    )


def test_timing_is_not_structural():
    events = [
        CashEvent("2027-01-01", "Tuition", "expense", 10000),
        CashEvent(
            "2027-01-10", "Transfer",
            "transfer", 10000, 32
        )
    ]

    r = structural_funding_assessment(
        500000, 0, events
    )

    assert not r["structural_deficit"]
    assert r["neutral_schedule_gap"] == 10000
    assert r["diagnosis"] == "Residual deterministic risk"


def test_future_income_included():
    events = [
        CashEvent(
            "2027-01-01", "Funding",
            "home_income", 320000
        ),
        CashEvent(
            "2027-01-02", "Scholarship",
            "usd_income", 1000
        ),
        CashEvent(
            "2027-01-03", "Transfer",
            "transfer", 10000, 32
        )
    ]

    r = structural_funding_assessment(0, 0, events)

    assert r["aggregate_usd_upper_bound"] == 11000


def test_emergency_excluded():
    events = [
        CashEvent(
            "2027-01-01", "Emergency expense",
            "expense", 5000
        )
    ]

    r = structural_funding_assessment(0, 0, events)

    assert r["base_obligations_usd"] == 0
    assert not r["structural_deficit"]


def test_neutral_fx_assumption():
    p = taiwan_student()

    r = structural_funding_assessment(
        1200000, 5000, p["events"],
        fx_mean_pct=10
    )

    assert r["aggregate_usd_upper_bound"] == pytest.approx(
        5000 + 1200000 / 35.2
    )


def test_additional_capital_included():
    p = taiwan_student()

    r = structural_funding_assessment(
        1200000, 5000, p["events"],
        additional_usd=2500
    )

    assert r["aggregate_usd_upper_bound"] == 45000


def test_unknown_exchange_rate():
    events = [
        CashEvent("2027-01-01", "Tuition", "expense", 1000)
    ]

    r = structural_funding_assessment(100000, 0, events)

    assert r["aggregate_usd_upper_bound"] is None
    assert r["diagnosis"] == "Aggregate funding undetermined"


def test_explicit_reference_rate():
    events = [
        CashEvent("2027-01-01", "Tuition", "expense", 1000)
    ]

    r = structural_funding_assessment(
        100000, 0, events, reference_rate=32
    )

    assert r["aggregate_usd_upper_bound"] == 3125
    assert not r["structural_deficit"]


def test_no_mutation():
    p = taiwan_student()
    original = list(p["events"])

    structural_funding_assessment(
        p["initial_home"],
        p["initial_usd"],
        p["events"]
    )

    assert p["events"] == original
