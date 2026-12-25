from dataclasses import replace

import pytest

from engine.education_investment import (
    default_pathways,
    InvestmentAssumptions,
)

from engine.education_sensitivity import (
    pathway_npv,
    break_even_salary,
    break_even_employment,
    maximum_cost_multiplier,
    required_annual_scholarship,
    salary_for_target_npv,
    scale_education_costs,
    investment_thresholds,
    sensitivity_analysis,
    salary_employment_matrix,
)


@pytest.fixture
def transfer():
    return default_pathways()[1]


@pytest.fixture
def domestic():
    return default_pathways()[2]


@pytest.mark.parametrize("index", [0, 1, 2])
def test_salary_break_even_identity(index):

    path = default_pathways()[index]

    salary = break_even_salary(path)

    assert salary > 0

    assert pathway_npv(
        replace(path, starting_salary=salary)
    ) == pytest.approx(0, abs=1e-6)


def test_employment_break_even_identity(transfer):

    probability = break_even_employment(transfer)

    assert 0 < probability < 1

    assert pathway_npv(
        replace(
            transfer,
            employment_probability=probability
        )
    ) == pytest.approx(0, abs=1e-6)


def test_impossible_employment(domestic):

    assert break_even_employment(domestic) is None


def test_zero_employment_salary(transfer):

    path = replace(
        transfer, employment_probability=0
    )

    assert break_even_salary(path) is None


def test_cost_multiplier_identity(transfer):

    multiplier = maximum_cost_multiplier(transfer)

    assert multiplier > 1

    assert pathway_npv(
        scale_education_costs(
            transfer, multiplier
        )
    ) == pytest.approx(0, abs=1e-6)


def test_cost_reduction_required(domestic):

    multiplier = maximum_cost_multiplier(domestic)

    assert 0 < multiplier < 1


def test_no_feasible_cost(transfer):

    path = replace(
        transfer, starting_salary=0
    )

    assert maximum_cost_multiplier(path) is None


def test_positive_npv_no_scholarship(transfer):

    assert required_annual_scholarship(
        transfer
    ) == 0


def test_scholarship_identity(domestic):

    scholarship = required_annual_scholarship(
        domestic
    )

    assert scholarship > 0

    path = replace(
        domestic,
        annual_scholarships=(scholarship,) * 4
    )

    assert pathway_npv(path) == pytest.approx(
        0, abs=1e-6
    )


def test_existing_scholarships(domestic):

    path = replace(
        domestic,
        annual_scholarships=(1000,) * 4
    )

    required = required_annual_scholarship(path)

    assert required == pytest.approx(
        required_annual_scholarship(domestic) - 1000
    )


def test_target_npv(transfer):

    salary = salary_for_target_npv(
        transfer, 100000
    )

    assert pathway_npv(
        replace(transfer, starting_salary=salary)
    ) == pytest.approx(100000, abs=1e-6)


def test_target_direct_university(transfer):

    direct = default_pathways()[0]

    target = pathway_npv(direct)

    salary = salary_for_target_npv(
        transfer, target
    )

    assert salary < transfer.starting_salary

    assert pathway_npv(
        replace(transfer, starting_salary=salary)
    ) == pytest.approx(target, abs=1e-6)


def test_invalid_target(transfer):

    with pytest.raises(ValueError):

        salary_for_target_npv(
            transfer, float("nan")
        )


@pytest.mark.parametrize(
    "multiplier", [-1, float("inf"), float("nan")]
)
def test_invalid_multiplier(transfer, multiplier):

    with pytest.raises(ValueError):

        scale_education_costs(
            transfer, multiplier
        )


def test_thresholds(transfer):

    result = investment_thresholds(transfer)

    assert result["baseline_npv"] > 0
    assert result["salary_margin"] > 0
    assert result["break_even_salary"] > 0


def test_sensitivity_count(transfer):

    assert len(
        sensitivity_analysis(transfer)
    ) == 6


def test_sensitivity_directions(transfer):

    rows = sensitivity_analysis(transfer)

    changes = {
        row["scenario"]: row["npv_change"]
        for row in rows
    }

    assert changes["Starting salary -20%"] < 0
    assert changes["Starting salary +20%"] > 0
    assert changes["Education costs +20%"] < 0
    assert changes["Education costs -20%"] > 0
    assert changes["Employment probability -10pp"] < 0


def test_matrix_dimensions(transfer):

    rows = salary_employment_matrix(
        transfer,
        [40000, 60000, 80000],
        [0.5, 0.75, 1]
    )

    assert len(rows) == 9


def test_matrix_monotonic_salary(transfer):

    rows = salary_employment_matrix(
        transfer,
        [40000, 60000, 80000],
        [1]
    )

    values = [row["npv"] for row in rows]

    assert values == sorted(values)


def test_matrix_monotonic_employment(transfer):

    rows = salary_employment_matrix(
        transfer,
        [80000],
        [0.5, 0.75, 1]
    )

    values = [row["npv"] for row in rows]

    assert values == sorted(values)


def test_matrix_baseline(transfer):

    rows = salary_employment_matrix(
        transfer, [80000], [1]
    )

    assert rows[0]["npv"] == pytest.approx(
        pathway_npv(transfer)
    )


def test_empty_matrix(transfer):

    with pytest.raises(ValueError):

        salary_employment_matrix(
            transfer, [], [1]
        )


def test_invalid_probability(transfer):

    with pytest.raises(ValueError):

        salary_employment_matrix(
            transfer, [80000], [1.5]
        )


def test_no_mutation(transfer):

    original = transfer.annual_costs

    investment_thresholds(transfer)
    sensitivity_analysis(transfer)

    assert transfer.annual_costs == original
    assert transfer.starting_salary == 80000


def test_discount_rate_effect(transfer):

    low = break_even_salary(
        transfer,
        InvestmentAssumptions(discount_rate=0.03)
    )

    high = break_even_salary(
        transfer,
        InvestmentAssumptions(discount_rate=0.10)
    )

    assert high > low


def test_reproducibility(transfer):

    assert (
        investment_thresholds(transfer)
        == investment_thresholds(transfer)
    )
