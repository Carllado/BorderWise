"""Quantitative tests for education cost projections."""

import pytest

from engine.inflation_projection import (
    InflationProjectionError,
    project_education_cost,
)


@pytest.mark.parametrize(
    "cost,inflation,years,expected",
    [
        (10000, 0, 4, 10000),
        (10000, 5, 1, 10500),
        (10000, 5, 2, 11025),
        (10000, 5, 3, 11576.25),
        (10000, 5, 4, 12155.0625),
        (10000, -5, 1, 9500),
        (10000, -5, 2, 9025),
        (10000, 100, 3, 80000),
    ],
)
def test_final_cost(cost, inflation, years, expected):
    result = project_education_cost(
        cost, inflation, years
    )

    assert result.final_cost == pytest.approx(expected)


def test_reference_projection():
    result = project_education_cost(33300, 3.73, 4)

    assert result.final_cost == pytest.approx(
        33300 * 1.0373 ** 4
    )


def test_annual_records():
    result = project_education_cost(10000, 5, 4)

    assert len(result.annual_costs) == 5
    assert [row.year for row in result.annual_costs] == [
        0, 1, 2, 3, 4
    ]


def test_initial_record():
    result = project_education_cost(10000, 5, 4)

    assert result.annual_costs[0].projected_cost == 10000
    assert result.annual_costs[0].additional_cost == 0


def test_additional_annual_cost():
    result = project_education_cost(10000, 5, 2)

    assert result.additional_annual_cost == pytest.approx(
        1025
    )


def test_cumulative_cost():
    result = project_education_cost(10000, 5, 2)

    assert result.cumulative_cost == pytest.approx(21525)


def test_cumulative_additional_cost():
    result = project_education_cost(10000, 5, 2)

    assert result.cumulative_additional_cost == pytest.approx(
        1525
    )


def test_zero_inflation_cumulative_cost():
    result = project_education_cost(10000, 0, 4)

    assert result.cumulative_cost == 40000
    assert result.cumulative_additional_cost == 0


def test_deflation_reduces_cumulative_cost():
    result = project_education_cost(10000, -5, 2)

    assert result.cumulative_cost == pytest.approx(18525)
    assert result.cumulative_additional_cost == pytest.approx(
        -1475
    )


def test_maximum_horizon():
    result = project_education_cost(10000, 2, 50)

    assert len(result.annual_costs) == 51


@pytest.mark.parametrize(
    "cost,inflation,years",
    [
        (0, 5, 4),
        (-100, 5, 4),
        (float("nan"), 5, 4),
        (float("inf"), 5, 4),
        (True, 5, 4),
        ("10000", 5, 4),
        (10000, -100, 4),
        (10000, -101, 4),
        (10000, float("nan"), 4),
        (10000, float("inf"), 4),
        (10000, True, 4),
        (10000, "5", 4),
        (10000, 5, 0),
        (10000, 5, -1),
        (10000, 5, 51),
        (10000, 5, 2.5),
        (10000, 5, True),
        (10000, 5, "4"),
    ],
)
def test_invalid_inputs(cost, inflation, years):
    with pytest.raises(InflationProjectionError):
        project_education_cost(cost, inflation, years)


def test_projection_overflow():
    with pytest.raises(InflationProjectionError):
        project_education_cost(1e308, 100, 4)


def test_cumulative_overflow():
    with pytest.raises(InflationProjectionError):
        project_education_cost(1e308, 0, 4)
