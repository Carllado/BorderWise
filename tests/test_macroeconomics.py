"""Tests for BorderWise V9.1 macroeconomic scenarios."""

from dataclasses import replace

import pytest

from data.demo_profiles import taiwan_student
from engine.cashflow import CashEvent, project_cashflow

from engine.macroeconomics import (
    MacroScenario,
    default_macro_scenarios,
    apply_macro_scenario,
    evaluate_macro_scenario,
    compare_macro_scenarios
)


@pytest.fixture
def profile():
    return taiwan_student()


@pytest.fixture
def events(profile):
    return tuple(profile["events"])


def evaluate(profile, scenario, events=None, names=()):

    return evaluate_macro_scenario(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"] if events is None else events,
        scenario,
        names
    )


def test_default_scenario_count():
    assert len(default_macro_scenarios()) == 9


def test_unique_scenario_ids():

    ids = [
        s.scenario_id
        for s in default_macro_scenarios()
    ]

    assert len(ids) == len(set(ids))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"fx_shock_pct": -100},
        {"expense_shock_pct": -101},
        {"funding_shock_pct": -100},
        {"fx_shock_pct": float("nan")},
        {"expense_shock_pct": float("inf")},
        {"transfer_delay_days": -1},
        {"transfer_delay_days": 91},
        {"transfer_delay_days": 1.5},
        {"transfer_delay_days": True}
    ]
)
def test_invalid_scenario(kwargs):

    with pytest.raises(ValueError):
        MacroScenario("TEST", "Invalid", **kwargs)


def test_empty_id():

    with pytest.raises(ValueError):
        MacroScenario("", "Test")


def test_empty_name():

    with pytest.raises(ValueError):
        MacroScenario("TEST", "")


def test_baseline_equivalence(profile):

    original = project_cashflow(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"]
    )

    result = evaluate(
        profile,
        MacroScenario("BASE", "Baseline")
    )

    for key in (
        "ending_home",
        "ending_usd",
        "maximum_shortfall",
        "failed_transfers",
        "total_expenses",
        "status",
        "timeline"
    ):
        assert result[key] == original[key]


def test_depreciation_reduces_home_balance(profile):

    base = evaluate(
        profile,
        MacroScenario("BASE", "Baseline")
    )

    stressed = evaluate(
        profile,
        MacroScenario(
            "FX", "Depreciation",
            fx_shock_pct=5
        )
    )

    assert stressed["ending_home"] < base["ending_home"]


def test_appreciation_preserves_home_balance(profile):

    base = evaluate(
        profile,
        MacroScenario("BASE", "Baseline")
    )

    favorable = evaluate(
        profile,
        MacroScenario(
            "FX", "Appreciation",
            fx_shock_pct=-10
        )
    )

    assert favorable["ending_home"] > base["ending_home"]


def test_expense_inflation(events):

    result = apply_macro_scenario(
        events,
        MacroScenario(
            "INF", "Inflation",
            expense_shock_pct=10
        )
    )

    original = {e.name: e for e in events}
    updated = {e.name: e for e in result["events"]}

    assert updated["Quarterly tuition"].amount == (
        pytest.approx(
            original["Quarterly tuition"].amount * 1.10
        )
    )


def test_emergency_not_inflated(events):

    result = apply_macro_scenario(
        events,
        MacroScenario(
            "INF", "Inflation",
            expense_shock_pct=20
        )
    )

    before = next(
        e for e in events
        if e.name == "Emergency expense"
    )

    after = next(
        e for e in result["events"]
        if e.name == "Emergency expense"
    )

    assert before.amount == after.amount


def test_first_transfer_delayed(events):

    result = apply_macro_scenario(
        events,
        MacroScenario(
            "BANK", "Disruption",
            transfer_delay_days=14
        )
    )

    transfers = [
        e for e in result["events"]
        if e.kind == "transfer"
    ]

    assert transfers[0].date == "2027-01-16"
    assert transfers[1].date == "2027-03-01"
    assert result["transfer_delayed"]


def test_delay_increases_shortfall(profile):

    base = evaluate(
        profile,
        MacroScenario("BASE", "Baseline")
    )

    delayed = evaluate(
        profile,
        MacroScenario(
            "BANK", "Disruption",
            transfer_delay_days=14
        )
    )

    assert (
        delayed["maximum_shortfall"]
        > base["maximum_shortfall"]
    )


def test_future_funding_reduction():

    events = [
        CashEvent(
            "2027-01-01",
            "Future family contribution",
            "home_income",
            100000
        )
    ]

    result = apply_macro_scenario(
        events,
        MacroScenario(
            "REC", "Recession",
            funding_shock_pct=-30
        ),
        ["Future family contribution"]
    )

    assert result["events"][0].amount == pytest.approx(
        70000
    )

    assert result["affected_funding_events"] == 1


def test_scholarship_preserved():

    events = [
        CashEvent(
            "2027-01-01",
            "Scholarship",
            "usd_income",
            10000
        )
    ]

    result = apply_macro_scenario(
        events,
        MacroScenario(
            "REC", "Recession",
            funding_shock_pct=-30
        ),
        ["Future family contribution"]
    )

    assert result["events"][0].amount == 10000
    assert result["affected_funding_events"] == 0


def test_existing_savings_preserved():

    result = evaluate_macro_scenario(
        100000,
        5000,
        [],
        MacroScenario(
            "REC", "Recession",
            funding_shock_pct=-40
        )
    )

    assert result["ending_home"] == 100000
    assert result["ending_usd"] == 5000


def test_missing_funding_exposure_reported(profile):

    result = evaluate(
        profile,
        MacroScenario(
            "REC", "Recession",
            funding_shock_pct=-30
        )
    )

    assert not result["funding_shock_applied"]
    assert result["affected_funding_events"] == 0


def test_no_transfer_delay():

    result = apply_macro_scenario(
        [],
        MacroScenario(
            "BANK", "Disruption",
            transfer_delay_days=14
        )
    )

    assert not result["transfer_delayed"]


def test_no_mutation(events):

    snapshot = tuple(
        replace(event)
        for event in events
    )

    apply_macro_scenario(
        events,
        default_macro_scenarios()[7]
    )

    assert events == snapshot


def test_comparison_count(profile):

    result = compare_macro_scenarios(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"]
    )

    assert len(result) == 9


def test_baseline_comparison_zero(profile):

    rows = compare_macro_scenarios(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"]
    )

    assert rows[0]["additional_shortfall"] == 0
    assert rows[0]["additional_expenses"] == 0
    assert rows[0]["ending_usd_change"] == 0


def test_duplicate_scenario_ids(profile):

    scenario = MacroScenario("DUP", "Duplicate")

    with pytest.raises(ValueError):

        compare_macro_scenarios(
            profile["initial_home"],
            profile["initial_usd"],
            profile["events"],
            [scenario, scenario]
        )


def test_empty_scenarios(profile):

    with pytest.raises(ValueError):

        compare_macro_scenarios(
            profile["initial_home"],
            profile["initial_usd"],
            profile["events"],
            []
        )


def test_reproducibility(profile):

    args = (
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"]
    )

    assert (
        compare_macro_scenarios(*args)
        == compare_macro_scenarios(*args)
    )
