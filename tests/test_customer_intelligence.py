import pytest

from data.customer_profiles import customer_portfolio

from engine.customer_intelligence import (
    classify_risk,
    diagnose_customer,
    evaluate_portfolio
)


@pytest.fixture(scope="module")
def customers():
    return customer_portfolio()


@pytest.fixture(scope="module")
def portfolio(customers):
    return evaluate_portfolio(
        customers,
        simulations=1000,
        seed=42
    )


def test_customer_count(customers):
    assert len(customers) == 6


def test_unique_ids(customers):
    ids = [c["customer_id"] for c in customers]
    assert len(ids) == len(set(ids))


def test_currency_coverage(customers):
    assert {
        c["currency"] for c in customers
    } == {"TWD", "JPY", "INR", "KRW"}


@pytest.mark.parametrize(
    "probability,expected",
    [
        (0.0, "LOW"),
        (0.049, "LOW"),
        (0.05, "MODERATE"),
        (0.199, "MODERATE"),
        (0.20, "HIGH"),
        (0.499, "HIGH"),
        (0.50, "CRITICAL"),
        (1.0, "CRITICAL")
    ]
)
def test_risk_classification(probability, expected):
    assert classify_risk(probability) == expected


@pytest.mark.parametrize("probability", [-0.1, 1.1])
def test_invalid_probability(probability):
    with pytest.raises(ValueError):
        classify_risk(probability)


def test_portfolio_count(portfolio):
    assert portfolio["customer_count"] == 6


def test_risk_class_counts(portfolio):
    assert sum(
        portfolio["risk_class_counts"].values()
    ) == 6


def test_probability_bounds(portfolio):
    for row in portfolio["customers"]:
        assert 0 <= row["risk_probability"] <= 1


def test_strategy_not_worse(portfolio):
    for row in portfolio["customers"]:
        assert (
            row["strategy_risk_probability"]
            <= row["risk_probability"] + 1e-12
        )


def test_tail_risk_consistency(portfolio):
    for row in portfolio["customers"]:
        assert row["cvar95"] >= row["var95"] - 1e-8


def test_deadline_sensitive_customer(portfolio):
    assert portfolio["customers"][0][
        "diagnosis"
    ] == "Transfer delays"


def test_currency_sensitive_customer(portfolio):
    assert portfolio["customers"][1][
        "diagnosis"
    ] == "Currency uncertainty"


def test_emergency_sensitive_customer(portfolio):
    assert portfolio["customers"][2][
        "diagnosis"
    ] == "Emergency expenses"


def test_resilient_customer(portfolio):
    assert portfolio["customers"][3][
        "risk_class"
    ] == "LOW"


def test_structural_deficit(portfolio):
    row = portfolio["customers"][5]

    assert row["diagnosis"] == "Structural funding deficit"
    assert row["residual_risk_probability"] == 1.0


def test_scholarship_income(customers):
    scholarships = [
        event for event in customers[4]["events"]
        if event.name == "Education scholarship"
    ]

    assert len(scholarships) == 1
    assert scholarships[0].amount == 10000
    assert scholarships[0].kind == "usd_income"


def test_reference_customer(customers):
    row = diagnose_customer(
        customers[0],
        simulations=10000,
        seed=42
    )

    assert row["risk_probability"] == pytest.approx(
        0.6936
    )


def test_reproducibility(customers):
    a = diagnose_customer(customers[0], 100, 42)
    b = diagnose_customer(customers[0], 100, 42)

    assert a == b


def test_no_mutation(customers):
    original = customers[0]["events"]

    diagnose_customer(customers[0], 100, 42)

    assert customers[0]["events"] == original


def test_empty_portfolio():
    with pytest.raises(ValueError):
        evaluate_portfolio([])


def test_duplicate_customers(customers):
    with pytest.raises(ValueError):
        evaluate_portfolio([
            customers[0],
            customers[0]
        ])


def test_equal_weight_average(portfolio):
    expected = sum(
        row["risk_probability"]
        for row in portfolio["customers"]
    ) / 6

    assert portfolio[
        "equal_weight_mean_risk"
    ] == pytest.approx(expected)
