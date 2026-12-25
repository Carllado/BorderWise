"""Tests for V9.2 probabilistic macro stress testing."""

from dataclasses import replace

import pytest

from data.demo_profiles import taiwan_student
from engine.cashflow import CashEvent
from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)

from engine.macroeconomics import (
    MacroScenario,
    default_macro_scenarios,
    evaluate_macro_scenario
)

from engine.macro_stress import (
    prepare_macro_events,
    evaluate_macro_risk,
    compare_macro_risk
)


@pytest.fixture
def profile():
    return taiwan_student()


@pytest.fixture
def config():
    return SimulationConfig(
        simulations=1000,
        seed=42
    )


@pytest.fixture
def results(profile, config):

    return compare_macro_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )


def test_macro_fx_applied_once(profile):

    result = prepare_macro_events(
        profile["events"],
        MacroScenario(
            "FX", "Depreciation",
            fx_shock_pct=20
        )
    )

    transfers = [
        e for e in result["events"]
        if e.kind == "transfer"
    ]

    assert transfers[0].exchange_rate == pytest.approx(
        38.4
    )


def test_baseline_equivalence(profile, config):

    original = simulate_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )

    result = evaluate_macro_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        MacroScenario("BASE", "Baseline"),
        config
    )

    assert (
        result["scenarios"]
        == original["scenarios"]
    )


def test_scenario_count(results):
    assert len(results) == 9


def test_baseline_zero_change(results):

    assert results[0]["risk_change_pp"] == 0
    assert results[0]["expected_gap_change"] == 0
    assert results[0]["cvar95_change"] == 0


def test_paired_counts(results, config):

    for row in results:

        assert (
            row["improved_count"]
            + row["worsened_count"]
            + row["unchanged_count"]
        ) == config.simulations


def test_paired_risk_identity(results, config):

    for row in results:

        expected = 100 * (
            row["worsened_count"]
            - row["improved_count"]
        ) / config.simulations

        assert row["risk_change_pp"] == pytest.approx(
            expected
        )


def test_probability_bounds(results):

    for row in results:

        assert (
            0 <= row["financial_risk_probability"] <= 1
        )


def test_probability_complement(results):

    for row in results:

        assert (
            row["financial_risk_probability"]
            + row["fully_funded_probability"]
        ) == pytest.approx(1)


def test_tail_risk_order(results):

    for row in results:

        assert row["var90"] <= row["var95"]
        assert row["var95"] <= row["var99"]
        assert row["cvar95"] >= row["var95"] - 1e-8


def test_banking_disruption(results):

    assert results[4]["financial_risk_probability"] == 1


def test_severe_crisis(results):

    assert results[7]["financial_risk_probability"] == 1


def test_income_shock_without_exposure(results):

    assert results[5]["affected_funding_events"] == 0
    assert results[5]["risk_change_pp"] == 0
    assert results[5]["expected_gap_change"] == 0


def test_funding_exposure(profile, config):

    events = list(profile["events"])

    events.append(
        CashEvent(
            "2027-02-01",
            "Future family contribution",
            "home_income",
            200000
        )
    )

    result = evaluate_macro_risk(
        profile["initial_home"],
        profile["initial_usd"],
        events,
        MacroScenario(
            "REC", "Recession",
            funding_shock_pct=-30
        ),
        config,
        ["Future family contribution"]
    )

    assert result["affected_funding_events"] == 1


def test_no_mutation(profile, config):

    snapshot = tuple(
        replace(event)
        for event in profile["events"]
    )

    evaluate_macro_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        default_macro_scenarios()[7],
        config
    )

    assert tuple(profile["events"]) == snapshot


def test_reproducibility(profile, config):

    args = (
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )

    assert (
        compare_macro_risk(*args)
        == compare_macro_risk(*args)
    )


def test_duplicate_ids(profile, config):

    scenario = MacroScenario("DUP", "Duplicate")

    with pytest.raises(ValueError):

        compare_macro_risk(
            profile["initial_home"],
            profile["initial_usd"],
            profile["events"],
            config,
            [scenario, scenario]
        )


def test_empty_scenarios(profile, config):

    with pytest.raises(ValueError):

        compare_macro_risk(
            profile["initial_home"],
            profile["initial_usd"],
            profile["events"],
            config,
            []
        )


def test_transfer_reordering_rejected():

    events = [
        CashEvent(
            "2027-01-01",
            "Transfer A",
            "transfer",
            1000,
            32
        ),
        CashEvent(
            "2027-01-05",
            "Transfer B",
            "transfer",
            1000,
            32
        )
    ]

    with pytest.raises(ValueError):

        prepare_macro_events(
            events,
            MacroScenario(
                "BANK", "Disruption",
                transfer_delay_days=14
            )
        )


@pytest.mark.parametrize(
    "scenario",
    default_macro_scenarios()
)
def test_deterministic_equivalence(profile, scenario):

    events = [
        replace(event, amount=0)
        if event.name == "Emergency expense"
        else event
        for event in profile["events"]
    ]

    config = SimulationConfig(
        simulations=10,
        fx_mean_pct=0,
        fx_std_pct=0,
        emergency_probability=0,
        max_transfer_delay=0,
        seed=42
    )

    deterministic = evaluate_macro_scenario(
        profile["initial_home"],
        profile["initial_usd"],
        events,
        scenario
    )

    probabilistic = evaluate_macro_risk(
        profile["initial_home"],
        profile["initial_usd"],
        events,
        scenario,
        config
    )

    assert probabilistic[
        "expected_funding_gap"
    ] == pytest.approx(
        deterministic["maximum_shortfall"]
    )

    for row in probabilistic["scenarios"]:

        assert row["ending_usd"] == pytest.approx(
            deterministic["ending_usd"]
        )

        assert row["ending_home"] == pytest.approx(
            deterministic["ending_home"]
        )
