import numpy as np
import pytest

from engine.advanced_risk import (
    value_at_risk,
    conditional_value_at_risk,
    wilson_interval,
    severity_distribution,
    analyze_losses,
    analyze_simulation
)


@pytest.fixture
def sample():
    return (
        [0] * 8000
        + [1000] * 1000
        + [5000] * 500
        + [10000] * 300
        + [25000] * 200
    )


def test_var90(sample):
    assert value_at_risk(sample, 0.90) == 1000


def test_var95(sample):
    assert value_at_risk(sample, 0.95) == 5000


def test_var99(sample):
    assert value_at_risk(sample, 0.99) == 25000


def test_cvar90(sample):
    assert conditional_value_at_risk(
        sample, 0.90
    ) == pytest.approx(10500)


def test_cvar95(sample):
    assert conditional_value_at_risk(
        sample, 0.95
    ) == pytest.approx(16000)


def test_cvar99(sample):
    assert conditional_value_at_risk(
        sample, 0.99
    ) == pytest.approx(25000)


def test_expected_funding_gap(sample):
    assert analyze_losses(sample)[
        "expected_funding_gap"
    ] == pytest.approx(1150)


def test_conditional_funding_gap(sample):
    assert analyze_losses(sample)[
        "conditional_funding_gap"
    ] == pytest.approx(5750)


def test_shortfall_probability(sample):
    assert analyze_losses(sample)[
        "shortfall_probability"
    ] == pytest.approx(0.20)


def test_zero_risk():
    result = analyze_losses([0] * 100)

    assert result["expected_funding_gap"] == 0
    assert result["conditional_funding_gap"] == 0
    assert result["var95"] == 0
    assert result["cvar95"] == 0
    assert result["shortfall_probability"] == 0


def test_constant_loss():
    result = analyze_losses([5000] * 100)

    assert result["shortfall_probability"] == 1
    assert result["cvar95"] == pytest.approx(5000)


def test_single_observation():
    assert conditional_value_at_risk(
        [5000], 0.95
    ) == pytest.approx(5000)


def test_fractional_tail():
    assert conditional_value_at_risk(
        [0, 10, 20, 30], 0.625
    ) == pytest.approx(40 / 1.5)


def test_sparse_extreme_loss():
    losses = [0] * 99 + [10000]

    assert value_at_risk(losses, 0.95) == 0

    assert conditional_value_at_risk(
        losses, 0.95
    ) == pytest.approx(2000)


def test_cvar_monotonicity(sample):
    result = analyze_losses(sample)

    assert (
        result["cvar90"]
        <= result["cvar95"]
        <= result["cvar99"]
    )


def test_tail_concentration(sample):
    result = analyze_losses(sample)

    assert result[
        "tail_loss_concentration_pct"
    ] == pytest.approx(100 * 800 / 1150)


def test_severity_distribution(sample):
    rows = severity_distribution(sample)

    assert sum(row["count"] for row in rows) == 10000

    assert sum(
        row["probability"] for row in rows
    ) == pytest.approx(1)


def test_severity_boundaries():
    rows = severity_distribution(
        [0, 1000, 5000, 10000, 25000, 25001]
    )

    assert [row["count"] for row in rows] == [1] * 6


def test_wilson_interval():
    result = wilson_interval(2000, 10000)

    assert result["estimate"] == 0.2

    assert (
        result["lower"]
        < 0.2
        < result["upper"]
    )

    assert result["lower"] == pytest.approx(
        0.19228, abs=0.0001
    )


def test_wilson_zero():
    result = wilson_interval(0, 100)

    assert result["lower"] == pytest.approx(0)
    assert result["upper"] > 0


def test_wilson_all():
    result = wilson_interval(100, 100)

    assert result["upper"] == pytest.approx(1)
    assert result["lower"] < 1


def test_wilson_sample_size():
    small = wilson_interval(20, 100)
    large = wilson_interval(2000, 10000)

    assert (
        large["upper"] - large["lower"]
        < small["upper"] - small["lower"]
    )


def test_invalid_empty_losses():
    with pytest.raises(ValueError):
        analyze_losses([])


def test_invalid_negative_losses():
    with pytest.raises(ValueError):
        analyze_losses([0, -100])


def test_invalid_nonfinite_losses():
    with pytest.raises(ValueError):
        analyze_losses([0, np.inf])


def test_invalid_dimensions():
    with pytest.raises(ValueError):
        analyze_losses([[0, 100]])


@pytest.mark.parametrize(
    "confidence", [0, 1, -0.5, 1.5, np.nan]
)
def test_invalid_confidence(confidence):
    with pytest.raises(ValueError):
        value_at_risk([0, 100], confidence)


def test_invalid_wilson_trials():
    with pytest.raises(ValueError):
        wilson_interval(0, 0)


def test_invalid_wilson_successes():
    with pytest.raises(ValueError):
        wilson_interval(101, 100)


def test_simulation_risk_overlap():
    simulation = {
        "scenarios": [
            {
                "maximum_shortfall": 0,
                "failed_transfers": 0
            },
            {
                "maximum_shortfall": 1000,
                "failed_transfers": 0
            },
            {
                "maximum_shortfall": 0,
                "failed_transfers": 1
            },
            {
                "maximum_shortfall": 5000,
                "failed_transfers": 1
            }
        ]
    }

    result = analyze_simulation(simulation)

    assert result["shortfall_probability"] == 0.5

    assert result[
        "transfer_failure_probability"
    ] == 0.5

    assert result[
        "financial_risk_probability"
    ] == 0.75

    assert result["fully_funded_probability"] == 0.25

    assert all(
        value == 0.25
        for value in result["risk_overlap"].values()
    )


def test_empty_simulation():
    with pytest.raises(ValueError):
        analyze_simulation({"scenarios": []})
