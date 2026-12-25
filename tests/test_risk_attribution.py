from dataclasses import replace

import pytest

from data.demo_profiles import taiwan_student

from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)

from engine.risk_attribution import (
    replay_scenarios,
    paired_risk_change,
    analyze_risk_factors
)


@pytest.fixture(scope="module")
def case():
    profile = taiwan_student()
    config = SimulationConfig(
        simulations=1000,
        seed=42
    )

    args = (
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )

    baseline = simulate_risk(*args)
    result = analyze_risk_factors(*args)

    return args, baseline, result


def test_baseline_replay(case):
    args, baseline, _ = case

    replay = replay_scenarios(
        *args, baseline["scenarios"]
    )

    assert replay["scenarios"] == baseline["scenarios"]


@pytest.mark.parametrize(
    "factor,field",
    [
        ("fx", "fx_shock_pct"),
        ("emergency", "emergency_cost"),
        ("delay", "transfer_delay_days")
    ]
)
def test_factor_isolation(case, factor, field):
    args, baseline, _ = case

    replay = replay_scenarios(
        *args,
        baseline["scenarios"],
        (factor,)
    )

    fields = [
        "fx_shock_pct",
        "emergency_cost",
        "transfer_delay_days"
    ]

    for before, after in zip(
        baseline["scenarios"],
        replay["scenarios"]
    ):
        assert after[field] == 0

        for other in fields:
            if other != field:
                assert after[other] == before[other]


def test_fx_preserves_configured_mean(case):
    args, baseline, _ = case

    modified = (
        *args[:3],
        replace(args[3], fx_mean_pct=4.0)
    )

    replay = replay_scenarios(
        *modified,
        baseline["scenarios"],
        ("fx",)
    )

    assert all(
        row["fx_shock_pct"] == 4.0
        for row in replay["scenarios"]
    )


def test_unknown_factor(case):
    args, baseline, _ = case

    with pytest.raises(ValueError):
        replay_scenarios(
            *args,
            baseline["scenarios"],
            ("unknown",)
        )


def test_experiment_count(case):
    _, _, result = case

    assert len(result["experiments"]) == 5
    assert len(result["ranked_factors"]) == 3


def test_baseline_probability(case):
    _, baseline, result = case

    assert result["baseline"][
        "financial_risk_probability"
    ] == baseline["financial_risk_probability"]


def test_baseline_reduction(case):
    _, _, result = case

    assert result["baseline"]["risk_reduction_pp"] == 0
    assert result["baseline"]["expected_gap_reduction"] == 0


def test_paired_counts(case):
    _, _, result = case

    for row in result["experiments"]:
        assert (
            row["improved_count"]
            + row["worsened_count"]
            + row["unchanged_count"]
        ) == result["simulations"]


def test_paired_risk_reduction(case):
    _, _, result = case

    for row in result["experiments"]:
        expected = 100 * (
            row["improved_count"]
            - row["worsened_count"]
        ) / result["simulations"]

        assert row["risk_reduction_pp"] == pytest.approx(
            expected
        )


def test_rank_order(case):
    _, _, result = case

    values = [
        row["risk_reduction_pp"]
        for row in result["ranked_factors"]
    ]

    assert values == sorted(values, reverse=True)


def test_all_factors_neutralized(case):
    _, _, result = case

    assert result["residual_risk_probability"] == 0


def test_reproducibility(case):
    args, _, result = case

    assert analyze_risk_factors(*args) == result


def test_no_event_mutation(case):
    args, _, _ = case

    before = list(args[2])

    analyze_risk_factors(*args)

    assert args[2] == before


def test_no_uncertainty():
    profile = taiwan_student()

    config = SimulationConfig(
        simulations=100,
        fx_std_pct=0,
        emergency_probability=0,
        max_transfer_delay=0
    )

    result = analyze_risk_factors(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        config
    )

    assert result["dominant_factor"] is None

    assert all(
        row["risk_reduction_pp"] == 0
        for row in result["experiments"]
    )


def test_invalid_pair_length():
    with pytest.raises(ValueError):
        paired_risk_change(
            {"scenarios": [{"simulation": 1}]},
            {"scenarios": []}
        )


def test_invalid_pair_ids():
    with pytest.raises(ValueError):
        paired_risk_change(
            {"scenarios": [{"simulation": 1}]},
            {"scenarios": [{"simulation": 2}]}
        )


def test_paired_improvement_and_worsening():
    def row(i, gap):
        return {
            "simulation": i,
            "maximum_shortfall": gap,
            "failed_transfers": 0
        }

    result = paired_risk_change(
        {"scenarios": [row(1, 100), row(2, 0)]},
        {"scenarios": [row(1, 0), row(2, 100)]}
    )

    assert result["improved_count"] == 1
    assert result["worsened_count"] == 1
    assert result["unchanged_count"] == 0
