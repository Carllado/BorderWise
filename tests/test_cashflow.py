import pytest

from engine.cashflow import (
    CashEvent,
    project_cashflow,
    cashflow_stress_test
)

from data.demo_profiles import taiwan_student


def run_demo(emergency=2500, shock=0):
    p = taiwan_student(emergency)

    return project_cashflow(
        p["initial_home"],
        p["initial_usd"],
        p["events"],
        shock
    )


def test_empty_timeline():
    r = project_cashflow(100000, 5000, [])

    assert r["ending_home"] == 100000
    assert r["ending_usd"] == 5000
    assert r["status"] == "FUNDED"


def test_expense():
    e = CashEvent(
        "2027-01-01", "Rent", "expense", 1000
    )

    r = project_cashflow(0, 5000, [e])

    assert r["ending_usd"] == 4000


def test_usd_income():
    e = CashEvent(
        "2027-01-01", "Income", "usd_income", 500
    )

    r = project_cashflow(0, 1000, [e])

    assert r["ending_usd"] == 1500


def test_home_income():
    e = CashEvent(
        "2027-01-01", "Family funding",
        "home_income", 50000
    )

    r = project_cashflow(100000, 0, [e])

    assert r["ending_home"] == 150000


def test_transfer():
    e = CashEvent(
        "2027-01-01", "Transfer",
        "transfer", 1000, 32, 0.5, 500
    )

    r = project_cashflow(100000, 0, [e])

    assert r["ending_usd"] == 1000
    assert r["ending_home"] == 67340
    assert r["total_transfer_fees"] == 660


def test_insufficient_home_funding():
    e = CashEvent(
        "2027-01-01", "Transfer",
        "transfer", 1000, 32
    )

    r = project_cashflow(1000, 0, [e])

    assert r["failed_transfers"] == 1
    assert r["ending_home"] == 1000
    assert r["ending_usd"] == 0
    assert r["status"] == "AT_RISK"


def test_shortfall():
    e = CashEvent(
        "2027-01-01", "Tuition",
        "expense", 5000
    )

    r = project_cashflow(0, 3000, [e])

    assert r["maximum_shortfall"] == 2000
    assert r["first_shortfall_date"] == "2027-01-01"


def test_chronological_order():
    events = [
        CashEvent(
            "2027-02-01", "Rent", "expense", 1000
        ),
        CashEvent(
            "2027-01-01", "Funding", "usd_income", 1000
        )
    ]

    r = project_cashflow(0, 0, events)

    assert r["maximum_shortfall"] == 0
    assert r["ending_usd"] == 0


def test_same_day_order():
    events = [
        CashEvent(
            "2027-01-01", "Rent", "expense", 1000
        ),
        CashEvent(
            "2027-01-01", "Funding", "usd_income", 1000
        )
    ]

    r = project_cashflow(0, 0, events)

    assert r["maximum_shortfall"] == 1000
    assert r["ending_usd"] == 0


def test_demo_ending_usd():
    assert run_demo()["ending_usd"] == 2200


def test_demo_ending_home():
    assert run_demo()["ending_home"] == pytest.approx(
        137720
    )


def test_demo_first_shortfall():
    assert run_demo()["first_shortfall_date"] == (
        "2027-02-15"
    )


def test_demo_maximum_shortfall():
    assert run_demo()["maximum_shortfall"] == 700


def test_demo_shortfall_events():
    assert run_demo()["shortfall_events"] == 2


def test_demo_without_emergency():
    r = run_demo(emergency=0)

    assert r["maximum_shortfall"] == 0
    assert r["status"] == "FUNDED"


def test_demo_fees():
    assert run_demo()["total_transfer_fees"] == (
        pytest.approx(6280)
    )


def test_adverse_fx():
    assert run_demo(shock=10)["ending_home"] < (
        run_demo()["ending_home"]
    )


def test_severe_fx_shock():
    r = run_demo(shock=20)

    assert r["failed_transfers"] == 1
    assert r["maximum_shortfall"] > 700


def test_stress_test():
    p = taiwan_student()

    results = cashflow_stress_test(
        p["initial_home"],
        p["initial_usd"],
        p["events"]
    )

    assert len(results) == 7
    assert results[2]["shock_pct"] == 0


def test_additional_liquidity():
    p = taiwan_student()

    r = project_cashflow(
        p["initial_home"],
        p["initial_usd"] + 700,
        p["events"]
    )

    assert r["maximum_shortfall"] == 0
    assert r["status"] == "FUNDED"


def test_invalid_event_type():
    with pytest.raises(ValueError):
        CashEvent(
            "2027-01-01", "Invalid", "unknown", 100
        )


def test_invalid_date():
    with pytest.raises(ValueError):
        CashEvent(
            "2027-02-30", "Rent", "expense", 100
        )


def test_negative_expense():
    with pytest.raises(ValueError):
        CashEvent(
            "2027-01-01", "Rent", "expense", -100
        )


def test_missing_exchange_rate():
    with pytest.raises(ValueError):
        CashEvent(
            "2027-01-01", "Transfer", "transfer", 100
        )


def test_invalid_initial_balance():
    with pytest.raises(ValueError):
        project_cashflow(-1000, 0, [])


def test_invalid_fx_shock():
    with pytest.raises(ValueError):
        project_cashflow(1000, 1000, [], -100)
