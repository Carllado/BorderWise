"""BorderWise V10.2 Education Pathway Intelligence."""

from dataclasses import dataclass
from math import isfinite, fsum

from engine.investment_math import (
    net_present_value,
    internal_rate_of_return,
    return_on_investment,
    profitability_index,
    payback_period,
)


def validate_amount(value, name):

    if not isfinite(value) or value < 0:
        raise ValueError(
            f"{name} must be finite and nonnegative"
        )


@dataclass(frozen=True)
class EducationPathway:

    name: str
    annual_costs: tuple
    starting_salary: float
    annual_scholarships: tuple = ()
    student_annual_income: float = 0.0
    salary_growth: float = 0.03
    cost_inflation: float = 0.0
    employment_probability: float = 1.0
    graduation_delay: int = 0
    delay_annual_cost: float = 0.0

    def __post_init__(self):

        object.__setattr__(
            self, "annual_costs",
            tuple(self.annual_costs)
        )

        object.__setattr__(
            self, "annual_scholarships",
            tuple(self.annual_scholarships)
        )

        if not self.name.strip():
            raise ValueError("Pathway name required")

        if not 1 <= len(self.annual_costs) <= 20:
            raise ValueError(
                "Education duration must be 1-20 years"
            )

        if self.annual_scholarships and (
            len(self.annual_scholarships)
            != len(self.annual_costs)
        ):
            raise ValueError(
                "Scholarship schedule must match costs"
            )

        for value in self.annual_costs:
            validate_amount(value, "Education cost")

        for value in self.annual_scholarships:
            validate_amount(value, "Scholarship")

        for name in (
            "starting_salary",
            "student_annual_income",
            "delay_annual_cost"
        ):
            validate_amount(getattr(self, name), name)

        for name in (
            "salary_growth",
            "cost_inflation"
        ):
            value = getattr(self, name)

            if not isfinite(value) or not -1 < value <= 1:
                raise ValueError(f"Invalid {name}")

        if not 0 <= self.employment_probability <= 1:
            raise ValueError(
                "Invalid employment probability"
            )

        if (
            type(self.graduation_delay) is not int
            or not 0 <= self.graduation_delay <= 10
        ):
            raise ValueError(
                "Invalid graduation delay"
            )

    @property
    def duration(self):

        return (
            len(self.annual_costs)
            + self.graduation_delay
        )


@dataclass(frozen=True)
class InvestmentAssumptions:

    horizon_years: int = 15
    discount_rate: float = 0.05
    alternative_salary: float = 20000.0
    alternative_salary_growth: float = 0.03

    def __post_init__(self):

        if (
            type(self.horizon_years) is not int
            or not 1 <= self.horizon_years <= 60
        ):
            raise ValueError("Invalid horizon")

        if (
            not isfinite(self.discount_rate)
            or not -1 < self.discount_rate <= 1
        ):
            raise ValueError("Invalid discount rate")

        validate_amount(
            self.alternative_salary,
            "Alternative salary"
        )

        if (
            not isfinite(self.alternative_salary_growth)
            or not -1 < self.alternative_salary_growth <= 1
        ):
            raise ValueError(
                "Invalid alternative salary growth"
            )


def project_pathway(pathway, assumptions=None):

    assumptions = (
        assumptions or InvestmentAssumptions()
    )

    if assumptions.horizon_years <= pathway.duration:
        raise ValueError(
            "Horizon must extend beyond graduation"
        )

    timeline = []

    for year in range(
        assumptions.horizon_years + 1
    ):

        # Beginning-of-year education costs.
        education_cost = 0.0
        scholarship = 0.0

        if year < len(pathway.annual_costs):

            education_cost = (
                pathway.annual_costs[year]
                * (1 + pathway.cost_inflation) ** year
            )

            if pathway.annual_scholarships:

                scholarship = (
                    pathway.annual_scholarships[year]
                )

        elif year < pathway.duration:

            education_cost = (
                pathway.delay_annual_cost
                * (1 + pathway.cost_inflation) ** year
            )

        # End-of-year income.
        # No earnings payment at time zero.
        student_income = 0.0
        career_income = 0.0
        alternative_income = 0.0

        if year >= 1:

            alternative_income = (
                assumptions.alternative_salary
                * (
                    1 + assumptions.alternative_salary_growth
                ) ** (year - 1)
            )

        if 1 <= year <= pathway.duration:

            student_income = (
                pathway.student_annual_income
            )

        elif year > pathway.duration:

            career_income = (
                pathway.starting_salary
                * (1 + pathway.salary_growth)
                ** (year - pathway.duration - 1)
                * pathway.employment_probability
            )

        net_cost = education_cost - scholarship

        pathway_cashflow = (
            student_income
            + career_income
            - net_cost
        )

        incremental_cashflow = (
            pathway_cashflow
            - alternative_income
        )

        timeline.append({

            "year": year,
            "education_cost": education_cost,
            "scholarship": scholarship,
            "net_education_cost": net_cost,
            "student_income": student_income,
            "career_income": career_income,
            "alternative_income": alternative_income,
            "pathway_cashflow": pathway_cashflow,
            "incremental_cashflow": incremental_cashflow,

            "discounted_incremental_cashflow": (
                incremental_cashflow
                / (1 + assumptions.discount_rate) ** year
            ),

        })

    return timeline


def evaluate_pathway(pathway, assumptions=None):

    assumptions = (
        assumptions or InvestmentAssumptions()
    )

    timeline = project_pathway(
        pathway, assumptions
    )

    cashflows = [
        row["incremental_cashflow"]
        for row in timeline
    ]

    rate = assumptions.discount_rate

    total = lambda key: fsum(
        row[key] for row in timeline
    )

    return {

        "name": pathway.name,
        "duration": pathway.duration,
        "horizon_years": assumptions.horizon_years,
        "discount_rate": rate,

        "gross_education_cost":
            total("education_cost"),

        "total_scholarships":
            total("scholarship"),

        "net_education_cost":
            total("net_education_cost"),

        "total_student_income":
            total("student_income"),

        "expected_career_income":
            total("career_income"),

        "alternative_income":
            total("alternative_income"),

        "nominal_incremental_benefit":
            fsum(cashflows),

        "npv":
            net_present_value(cashflows, rate),

        "irr":
            internal_rate_of_return(cashflows),

        "roi":
            return_on_investment(cashflows),

        "profitability_index":
            profitability_index(cashflows, rate),

        "payback_period":
            payback_period(cashflows),

        "discounted_payback_period":
            payback_period(cashflows, rate),

        "timeline": timeline,

    }


def compare_pathways(pathways, assumptions=None):

    assumptions = (
        assumptions or InvestmentAssumptions()
    )

    pathways = tuple(pathways)

    if not pathways:
        raise ValueError("No pathways supplied")

    names = [path.name for path in pathways]

    if len(set(names)) != len(names):
        raise ValueError("Duplicate pathway names")

    results = [
        evaluate_pathway(path, assumptions)
        for path in pathways
    ]

    ranked = sorted(
        results,
        key=lambda row: row["npv"],
        reverse=True
    )

    baseline_npv = results[0]["npv"]

    for rank, row in enumerate(ranked, 1):

        row["npv_rank"] = rank

        row["npv_difference_vs_first"] = (
            row["npv"] - baseline_npv
        )

    return ranked


def default_pathways():

    return (

        EducationPathway(
            name="Direct university",
            annual_costs=(80000,) * 4,
            starting_salary=80000,
        ),

        EducationPathway(
            name="Community college + transfer",
            annual_costs=(
                20000, 20000, 80000, 80000
            ),
            starting_salary=80000,
        ),

        EducationPathway(
            name="Domestic university",
            annual_costs=(10000,) * 4,
            starting_salary=35000,
        ),

    )
