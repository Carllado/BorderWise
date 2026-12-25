from dataclasses import replace

import pytest

from data.financial_profiles import (
    default_financial_profile,
    demo_financial_profiles
)

from engine.personalized_assessment import (
    assess_customer,
    classify_assessment_risk,
    permitted_advance_days,
    assessment_allocations
)


@pytest.fixture(scope="module")
def profile():
    return default_financial_profile()


@pytest.fixture(scope="module")
def assessment(profile):
    return assess_customer(
        profile,
        simulations=1000,
        seed=42
    )


def test_assessment_version(assessment):
    assert assessment["assessment_version"] == "13.2"


def test_resources(assessment):
    assert assessment["overview"]["aggregate_resources_usd"] == 42500


def test_base_obligations(assessment):
    assert assessment["overview"]["base_expenses_usd"] == 33300


def test_liquidity_gap(assessment):
    assert assessment["overview"]["maximum_shortfall_usd"] == 700


def test_risk_probability(assessment):
    assert assessment["risk"]["financial_risk_probability"] == pytest.approx(
        0.665
    )


def test_risk_class(assessment):
    assert assessment["risk_class"] == "CRITICAL"


def test_dominant_factor(assessment):
    assert assessment["attribution"]["dominant_factor"] == "Transfer delays"


def test_advance_limit(profile):
    assert permitted_advance_days(profile) == 1


def test_allocations_respect_dates(profile):
    assert all(
        candidate.advance_days <= 1
        for candidate in assessment_allocations(profile)
    )


def test_no_unapproved_external_funding(profile):
    assert all(
        candidate.external_usd == 0
        for candidate in assessment_allocations(profile)
    )


def test_external_funding_limit(profile):
    modified = replace(
        profile,
        maximum_external_usd=1500
    )

    assert max(
        candidate.external_usd
        for candidate in assessment_allocations(modified)
    ) == 1500


def test_capital_constraints(assessment):
    for row in assessment["capital"]["results"]:
        assert row["external_usd"] == 0
        assert row["advance_days"] <= 1


def test_baseline_consistency(assessment):
    assert assessment["capital"]["baseline"][
        "financial_risk_probability"
    ] == pytest.approx(
        assessment["risk"]["financial_risk_probability"]
    )


def test_fx_stress_count(assessment):
    assert len(assessment["fx_stress"]) == 5


def test_financing_not_double_counted(assessment):
    assert not assessment["financing_requirement"][
        "loan_proceeds_included"
    ]


def test_repayment_not_claimed(assessment):
    assert not assessment["financing_requirement"][
        "repayment_affordability_assessed"
    ]


def test_action_plan(assessment):
    assert len(assessment["action_plan"]) > 0


def test_liquidity_action(assessment):
    assert any(
        action["category"] == "Liquidity"
        for action in assessment["action_plan"]
    )


def test_structural_deficit():
    profile = demo_financial_profiles()["CUS-006"]

    result = assess_customer(
        profile,
        simulations=100,
        seed=42
    )

    assert result["financing_requirement"][
        "minimum_structural_gap_usd"
    ] == pytest.approx(10123.52941176)

    assert any(
        action["category"] == "Funding sufficiency"
        for action in result["action_plan"]
    )


def test_no_transfer_timing(profile):

    modified = replace(
        profile,
        events=tuple(
            event for event in profile.events
            if event.kind != "transfer"
        )
    )

    assert permitted_advance_days(modified) == 0


def test_reproducibility(profile):

    first = assess_customer(profile, simulations=100)
    second = assess_customer(profile, simulations=100)

    assert first["risk"] == second["risk"]
    assert first["capital"] == second["capital"]


@pytest.mark.parametrize("probability,expected", [
    (0.0, "LOW"),
    (0.049, "LOW"),
    (0.05, "MODERATE"),
    (0.199, "MODERATE"),
    (0.20, "HIGH"),
    (0.499, "HIGH"),
    (0.50, "CRITICAL"),
    (1.0, "CRITICAL")
])
def test_risk_classification(probability, expected):
    assert classify_assessment_risk(probability) == expected
