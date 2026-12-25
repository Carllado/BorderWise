"""BorderWise V10.3 Education Investment Sensitivity."""

from dataclasses import replace
from math import isfinite

from engine.education_investment import (
    InvestmentAssumptions,
    evaluate_pathway,
)


def pathway_npv(pathway, assumptions=None):

    return evaluate_pathway(
        pathway, assumptions
    )["npv"]


def break_even_salary(pathway, assumptions=None):

    assumptions = assumptions or InvestmentAssumptions()

    zero = pathway_npv(
        replace(pathway, starting_salary=0),
        assumptions
    )

    unit = pathway_npv(
        replace(pathway, starting_salary=1000),
        assumptions
    )

    coefficient = (unit - zero) / 1000

    if zero >= 0:
        return 0.0

    if coefficient <= 0:
        return None

    return -zero / coefficient


def break_even_employment(pathway, assumptions=None):

    assumptions = assumptions or InvestmentAssumptions()

    zero = pathway_npv(
        replace(pathway, employment_probability=0),
        assumptions
    )

    full = pathway_npv(
        replace(pathway, employment_probability=1),
        assumptions
    )

    if zero >= 0:
        return 0.0

    coefficient = full - zero

    if coefficient <= 0:
        return None

    required = -zero / coefficient

    if required > 1 + 1e-10:
        return None

    return min(1.0, required)


def scale_education_costs(pathway, multiplier):

    if not isfinite(multiplier) or multiplier < 0:
        raise ValueError("Invalid cost multiplier")

    return replace(
        pathway,
        annual_costs=tuple(
            cost * multiplier
            for cost in pathway.annual_costs
        ),
        delay_annual_cost=(
            pathway.delay_annual_cost * multiplier
        )
    )


def maximum_cost_multiplier(pathway, assumptions=None):

    assumptions = assumptions or InvestmentAssumptions()

    zero = pathway_npv(
        scale_education_costs(pathway, 0),
        assumptions
    )

    current = pathway_npv(
        pathway, assumptions
    )

    coefficient = zero - current

    if zero < 0:
        return None

    if coefficient <= 0:
        return None

    return zero / coefficient


def required_annual_scholarship(
    pathway, assumptions=None
):

    assumptions = assumptions or InvestmentAssumptions()

    current = pathway_npv(
        pathway, assumptions
    )

    if current >= 0:
        return 0.0

    existing = (
        pathway.annual_scholarships
        or (0.0,) * len(pathway.annual_costs)
    )

    modified = replace(
        pathway,
        annual_scholarships=tuple(
            value + 1000 for value in existing
        )
    )

    improved = pathway_npv(
        modified, assumptions
    )

    coefficient = (improved - current) / 1000

    if coefficient <= 0:
        return None

    return -current / coefficient


def salary_for_target_npv(
    pathway, target_npv, assumptions=None
):

    if not isfinite(target_npv):
        raise ValueError("Invalid target NPV")

    assumptions = assumptions or InvestmentAssumptions()

    zero = pathway_npv(
        replace(pathway, starting_salary=0),
        assumptions
    )

    unit = pathway_npv(
        replace(pathway, starting_salary=1000),
        assumptions
    )

    coefficient = (unit - zero) / 1000

    if zero >= target_npv:
        return 0.0

    if coefficient <= 0:
        return None

    return (target_npv - zero) / coefficient


def investment_thresholds(pathway, assumptions=None):

    assumptions = assumptions or InvestmentAssumptions()

    baseline = evaluate_pathway(
        pathway, assumptions
    )

    salary = break_even_salary(
        pathway, assumptions
    )

    employment = break_even_employment(
        pathway, assumptions
    )

    multiplier = maximum_cost_multiplier(
        pathway, assumptions
    )

    scholarship = required_annual_scholarship(
        pathway, assumptions
    )

    return {

        "name": pathway.name,
        "baseline_npv": baseline["npv"],

        "break_even_salary": salary,
        "break_even_employment": employment,

        "maximum_cost_multiplier": multiplier,

        "maximum_modeled_education_cost": (
            None if multiplier is None
            else multiplier
            * baseline["gross_education_cost"]
        ),

        "additional_annual_scholarship_required":
            scholarship,

        "salary_margin": (
            None if salary is None
            else pathway.starting_salary - salary
        ),

    }


def sensitivity_analysis(pathway, assumptions=None):

    assumptions = assumptions or InvestmentAssumptions()

    baseline = pathway_npv(
        pathway, assumptions
    )

    experiments = [

        (
            "Starting salary -20%",
            replace(
                pathway,
                starting_salary=pathway.starting_salary * 0.8
            ),
            assumptions
        ),

        (
            "Starting salary +20%",
            replace(
                pathway,
                starting_salary=pathway.starting_salary * 1.2
            ),
            assumptions
        ),

        (
            "Education costs +20%",
            scale_education_costs(pathway, 1.2),
            assumptions
        ),

        (
            "Education costs -20%",
            scale_education_costs(pathway, 0.8),
            assumptions
        ),

        (
            "Employment probability -10pp",
            replace(
                pathway,
                employment_probability=max(
                    0,
                    pathway.employment_probability - 0.10
                )
            ),
            assumptions
        ),

        (
            "Discount rate +2pp",
            pathway,
            replace(
                assumptions,
                discount_rate=min(
                    1.0,
                    assumptions.discount_rate + 0.02
                )
            )
        ),

    ]

    rows = []

    for name, modified, config in experiments:

        npv = pathway_npv(modified, config)

        rows.append({

            "scenario": name,
            "baseline_npv": baseline,
            "npv": npv,
            "npv_change": npv - baseline,
            "nonnegative_npv": npv >= 0,

        })

    return rows


def salary_employment_matrix(
    pathway,
    salaries,
    probabilities,
    assumptions=None
):

    assumptions = assumptions or InvestmentAssumptions()

    salaries = tuple(salaries)
    probabilities = tuple(probabilities)

    if not salaries or not probabilities:
        raise ValueError("Empty sensitivity matrix")

    rows = []

    for salary in salaries:

        for probability in probabilities:

            modified = replace(
                pathway,
                starting_salary=salary,
                employment_probability=probability
            )

            npv = pathway_npv(
                modified, assumptions
            )

            rows.append({

                "starting_salary": salary,
                "employment_probability": probability,
                "npv": npv,
                "nonnegative_npv": npv >= 0,

            })

    return rows
