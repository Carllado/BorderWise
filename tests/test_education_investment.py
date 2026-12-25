from dataclasses import replace

import pytest

from engine.education_investment import (
    EducationPathway,
    InvestmentAssumptions,
    default_pathways,
    project_pathway,
    evaluate_pathway,
    compare_pathways,
)


@pytest.fixture
def pathways():
    return default_pathways()


@pytest.fixture
def assumptions():
    return InvestmentAssumptions()


@pytest.fixture
def transfer(pathways):
    return pathways[1]


def test_default_pathways(pathways):
    assert len(pathways) == 3


@pytest.mark.parametrize(
    "index,cost",
    [(0, 320000), (1, 200000), (2, 40000)]
)
def test_education_cost(pathways, index, cost):

    result = evaluate_pathway(pathways[index])

    assert result["gross_education_cost"] == cost


def test_common_horizon(pathways):

    results = compare_pathways(pathways)

    assert all(
        len(row["timeline"]) == 16
        for row in results
    )


def test_time_zero(transfer):

    row = project_pathway(transfer)[0]

    assert row["education_cost"] == 20000
    assert row["career_income"] == 0
    assert row["alternative_income"] == 0


def test_first_career_payment(transfer):

    rows = project_pathway(transfer)

    assert rows[4]["career_income"] == 0
    assert rows[5]["career_income"] == 80000


def test_salary_growth(transfer):

    rows = project_pathway(transfer)

    assert rows[6]["career_income"] == pytest.approx(
        82400
    )


def test_transfer_cost_savings(pathways):

    direct = evaluate_pathway(pathways[0])
    transfer = evaluate_pathway(pathways[1])

    assert (
        direct["net_education_cost"]
        - transfer["net_education_cost"]
    ) == 120000


def test_transfer_npv_advantage(pathways):

    direct = evaluate_pathway(pathways[0])
    transfer = evaluate_pathway(pathways[1])

    expected = 60000 + 60000 / 1.05

    assert (
        transfer["npv"] - direct["npv"]
    ) == pytest.approx(expected)


def test_scholarships(transfer):

    modified = replace(
        transfer,
        annual_scholarships=(5000,) * 4
    )

    result = evaluate_pathway(modified)

    assert result["total_scholarships"] == 20000
    assert result["net_education_cost"] == 180000


def test_scholarships_improve_npv(transfer):

    modified = replace(
        transfer,
        annual_scholarships=(5000,) * 4
    )

    assert (
        evaluate_pathway(modified)["npv"]
        > evaluate_pathway(transfer)["npv"]
    )


def test_cost_inflation(transfer):

    modified = replace(
        transfer, cost_inflation=0.10
    )

    rows = project_pathway(modified)

    assert rows[1]["education_cost"] == pytest.approx(
        22000
    )


def test_employment_probability(transfer):

    modified = replace(
        transfer, employment_probability=0.8
    )

    rows = project_pathway(modified)

    assert rows[5]["career_income"] == 64000


def test_zero_employment(transfer):

    modified = replace(
        transfer, employment_probability=0
    )

    result = evaluate_pathway(modified)

    assert result["expected_career_income"] == 0


def test_graduation_delay(transfer):

    modified = replace(
        transfer,
        graduation_delay=1,
        delay_annual_cost=80000
    )

    rows = project_pathway(modified)

    assert modified.duration == 5
    assert rows[4]["education_cost"] == 80000
    assert rows[5]["career_income"] == 0
    assert rows[6]["career_income"] == 80000


def test_delay_reduces_npv(transfer):

    modified = replace(
        transfer,
        graduation_delay=1,
        delay_annual_cost=80000
    )

    assert (
        evaluate_pathway(modified)["npv"]
        < evaluate_pathway(transfer)["npv"]
    )


def test_student_income(transfer):

    modified = replace(
        transfer,
        student_annual_income=5000
    )

    result = evaluate_pathway(modified)

    assert result["total_student_income"] == 20000


def test_alternative_income_consistency(pathways):

    results = compare_pathways(pathways)

    assert len({
        row["alternative_income"]
        for row in results
    }) == 1


def test_incremental_accounting(transfer):

    for row in project_pathway(transfer):

        expected = (
            row["student_income"]
            + row["career_income"]
            - row["education_cost"]
            + row["scholarship"]
            - row["alternative_income"]
        )

        assert row["incremental_cashflow"] == (
            pytest.approx(expected)
        )


def test_npv_accounting(transfer):

    result = evaluate_pathway(transfer)

    expected = sum(
        row["discounted_incremental_cashflow"]
        for row in result["timeline"]
    )

    assert result["npv"] == pytest.approx(expected)


def test_zero_discount_rate(transfer):

    assumptions = InvestmentAssumptions(
        discount_rate=0
    )

    result = evaluate_pathway(
        transfer, assumptions
    )

    assert result["npv"] == pytest.approx(
        result["nominal_incremental_benefit"]
    )


def test_rank_order(pathways):

    results = compare_pathways(pathways)

    values = [row["npv"] for row in results]

    assert values == sorted(values, reverse=True)

    assert [
        row["npv_rank"] for row in results
    ] == [1, 2, 3]


def test_reference_difference(pathways):

    results = compare_pathways(pathways)

    direct = next(
        row for row in results
        if row["name"] == "Direct university"
    )

    assert direct["npv_difference_vs_first"] == 0


def test_no_mutation(transfer):

    original = transfer.annual_costs

    evaluate_pathway(transfer)

    assert transfer.annual_costs == original


def test_reproducibility(transfer):

    assert (
        evaluate_pathway(transfer)
        == evaluate_pathway(transfer)
    )


@pytest.mark.parametrize(
    "probability", [-0.1, 1.1, float("nan")]
)
def test_invalid_employment(transfer, probability):

    with pytest.raises(ValueError):

        replace(
            transfer,
            employment_probability=probability
        )


@pytest.mark.parametrize(
    "cost", [-1000, float("inf"), float("nan")]
)
def test_invalid_cost(cost):

    with pytest.raises(ValueError):

        EducationPathway(
            "Invalid", (cost,), 50000
        )


def test_invalid_scholarship_schedule(transfer):

    with pytest.raises(ValueError):

        replace(
            transfer,
            annual_scholarships=(5000,)
        )


def test_invalid_horizon(transfer):

    with pytest.raises(ValueError):

        evaluate_pathway(
            transfer,
            InvestmentAssumptions(horizon_years=4)
        )


def test_invalid_delay(transfer):

    with pytest.raises(ValueError):

        replace(transfer, graduation_delay=-1)


def test_empty_comparison():

    with pytest.raises(ValueError):
        compare_pathways([])


def test_duplicate_pathways(transfer):

    with pytest.raises(ValueError):
        compare_pathways([transfer, transfer])
