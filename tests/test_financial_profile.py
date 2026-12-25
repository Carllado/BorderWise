from dataclasses import replace

import pytest

from engine.cashflow import CashEvent, project_cashflow
from engine.financial_profile import (
    CustomerProfile,
    profile_overview
)
from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)
from data.financial_profiles import (
    default_financial_profile,
    demo_financial_profiles
)
from data.customer_profiles import customer_portfolio


@pytest.fixture
def profile():
    return default_financial_profile()


def test_six_demo_profiles():
    assert len(demo_financial_profiles()) == 6


def test_default_currency(profile):
    assert profile.currency == "TWD"


def test_initial_resources(profile):
    result = profile_overview(profile)
    assert result["initial_resources_usd"] == 42500


def test_base_expenses(profile):
    assert profile_overview(profile)["base_expenses_usd"] == 33300


def test_emergency_expenses(profile):
    assert profile_overview(profile)["emergency_expenses_usd"] == 2500


def test_aggregate_buffer(profile):
    assert profile_overview(profile)["aggregate_buffer_usd"] == 9200


def test_transfers_not_counted_as_new_wealth(profile):
    result = profile_overview(profile)
    assert result["planned_transfer_usd"] == 33000
    assert result["aggregate_resources_usd"] == 42500


def test_default_liquidity_gap(profile):
    assert profile_overview(profile)["maximum_shortfall_usd"] == 700


def test_first_shortfall_date(profile):
    assert profile_overview(profile)["first_shortfall_date"] == "2027-02-15"


def test_ending_balances(profile):
    result = profile_overview(profile)
    assert result["ending_home"] == pytest.approx(137720)
    assert result["ending_usd"] == pytest.approx(2200)


def test_transfer_fees(profile):
    assert profile_overview(profile)["transfer_fees_home"] == pytest.approx(6280)


def test_structural_gap():
    profile = demo_financial_profiles()["CUS-006"]
    assert profile_overview(profile)["structural_gap_usd"] == pytest.approx(
        10123.52941176
    )


def test_scholarship_counted_once():
    profile = demo_financial_profiles()["CUS-005"]
    assert profile_overview(profile)["aggregate_resources_usd"] == pytest.approx(
        43125
    )


def test_shared_transfer_assumptions(profile):
    modified = replace(
        profile,
        exchange_rate=35,
        markup_pct=1,
        fixed_fee=100
    )

    for event in modified.normalized_events():
        if event.kind == "transfer":
            assert event.exchange_rate == 35
            assert event.markup_pct == 1
            assert event.fixed_fee == 100


def test_original_profiles_unchanged():
    profiles = demo_financial_profiles()

    for original in customer_portfolio():

        expected = project_cashflow(
            original["initial_home"],
            original["initial_usd"],
            original["events"]
        )

        actual = profile_overview(
            profiles[original["customer_id"]]
        )["cashflow"]

        assert actual == expected


def test_monte_carlo_compatibility(profile):
    result = simulate_risk(
        **profile.engine_inputs(),
        config=replace(
            profile.risk_config,
            simulations=10000,
            seed=42
        )
    )

    assert result["financial_risk_probability"] == pytest.approx(
        0.6936
    )


@pytest.mark.parametrize("field,value", [
    ("initial_home", -1),
    ("initial_usd", -1),
    ("exchange_rate", 0),
    ("markup_pct", -1),
    ("fixed_fee", -1),
    ("minimum_home_reserve", -1),
    ("maximum_external_usd", -1),
    ("currency", "INVALID"),
    ("name", ""),
    ("end_date", "2026-12-31")
])
def test_invalid_profile(profile, field, value):
    with pytest.raises(ValueError):
        replace(profile, **{field: value})


def test_outside_planning_period(profile):
    with pytest.raises(ValueError):
        replace(
            profile,
            events=profile.events + (
                CashEvent(
                    "2027-04-01",
                    "Additional tuition",
                    "expense",
                    1000
                ),
            )
        )


def test_duplicate_emergency(profile):
    with pytest.raises(ValueError):
        replace(
            profile,
            events=profile.events + (
                CashEvent(
                    "2027-02-20",
                    "Emergency expense",
                    "expense",
                    500
                ),
            )
        )


def test_missing_emergency(profile):
    with pytest.raises(ValueError):
        replace(
            profile,
            events=tuple(
                event for event in profile.events
                if event.name.lower() != "emergency expense"
            )
        )


def test_additional_reserve_not_in_baseline(profile):
    with pytest.raises(ValueError):
        replace(
            profile,
            risk_config=replace(
                profile.risk_config,
                additional_usd=2500
            )
        )


def test_custom_schedule():

    profile = CustomerProfile(
        initial_home=32000,
        initial_usd=1000,
        events=(
            CashEvent(
                "2027-01-05",
                "Custom tuition",
                "expense",
                1500
            ),
        ),
        risk_config=SimulationConfig(
            emergency_probability=0
        )
    )

    result = profile_overview(profile)

    assert result["aggregate_resources_usd"] == 2000
    assert result["structural_gap_usd"] == 0
    assert result["maximum_shortfall_usd"] == 500


def test_no_expenses():

    profile = CustomerProfile(
        risk_config=SimulationConfig(
            emergency_probability=0
        )
    )

    result = profile_overview(profile)

    assert result["coverage_pct"] is None
    assert result["structural_gap_usd"] == 0


def test_events_are_immutable(profile):
    assert isinstance(profile.events, tuple)
