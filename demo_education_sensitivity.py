from engine.education_investment import (
    default_pathways,
    InvestmentAssumptions,
)

from engine.education_sensitivity import (
    investment_thresholds,
    sensitivity_analysis,
    salary_employment_matrix,
    salary_for_target_npv,
    pathway_npv,
)


def money(value):

    if value is None:
        return "Not feasible / undefined"

    return f"${value:,.2f}"


def percentage(value):

    if value is None:
        return "Not feasible / undefined"

    return f"{value * 100:.2f}%"


assumptions = InvestmentAssumptions()
pathways = default_pathways()

print("=" * 72)
print("BORDERWISE V10.3")
print("Education Investment Sensitivity Intelligence")
print("=" * 72)

for pathway in pathways:

    result = investment_thresholds(
        pathway, assumptions
    )

    print("\n" + "-" * 65)
    print(pathway.name)

    print(
        "Baseline NPV:",
        money(result["baseline_npv"])
    )

    print(
        "Break-even starting salary:",
        money(result["break_even_salary"])
    )

    print(
        "Break-even employment probability:",
        percentage(result["break_even_employment"])
    )

    print(
        "Maximum modeled education cost:",
        money(result["maximum_modeled_education_cost"])
    )

    print(
        "Additional annual scholarship required:",
        money(
            result[
                "additional_annual_scholarship_required"
            ]
        )
    )

    print(
        "Starting salary margin:",
        money(result["salary_margin"])
    )


transfer = pathways[1]
direct = pathways[0]

target = pathway_npv(direct, assumptions)

print("\n[COMPETITIVE PATHWAY THRESHOLD]")

print(
    "Direct university NPV:",
    money(target)
)

print(
    "Transfer salary required to match direct NPV:",
    money(
        salary_for_target_npv(
            transfer, target, assumptions
        )
    )
)

print("\n[SENSITIVITY ANALYSIS]")

for row in sensitivity_analysis(
    transfer, assumptions
):

    print(
        f"{row['scenario']:35s} | "
        f"NPV {money(row['npv']):>15s} | "
        f"Change {money(row['npv_change']):>15s}"
    )


salaries = list(range(40000, 100001, 10000))

probabilities = [
    0.5, 0.6, 0.7, 0.8, 0.9, 1.0
]

matrix = salary_employment_matrix(
    transfer,
    salaries,
    probabilities,
    assumptions
)

print("\n[SALARY / EMPLOYMENT STRESS MATRIX]")

print(
    f"{'Salary':>10s}",
    *(f"{p:>12.0%}" for p in probabilities)
)

for salary in salaries:

    rows = [
        row for row in matrix
        if row["starting_salary"] == salary
    ]

    print(
        f"${salary:>9,}",
        *(f"{row['npv']:>12,.0f}" for row in rows)
    )

positive = sum(
    row["nonnegative_npv"]
    for row in matrix
)

print("\nMatrix combinations:", len(matrix))

print(
    "Nonnegative NPV combinations:",
    positive
)

print(
    "Negative NPV combinations:",
    len(matrix) - positive
)

print(
    "\nThese are synthetic scenario thresholds, "
    "not salary forecasts, loan eligibility "
    "or household affordability assessments."
)

print("\nV10.3 demonstration complete.")
