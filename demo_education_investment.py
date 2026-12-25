from dataclasses import replace

from engine.education_investment import (
    InvestmentAssumptions,
    default_pathways,
    evaluate_pathway,
    compare_pathways,
)


def money(value):
    return f"${value:,.2f}"


def percentage(value):

    if value is None:
        return "N/A"

    return f"{value * 100:.2f}%"


def years(value):

    if value is None:
        return "Not recovered"

    return f"{value:.2f} years"


print("=" * 72)
print("BORDERWISE V10.2")
print("Education Pathway Intelligence")
print("=" * 72)

assumptions = InvestmentAssumptions()

pathways = default_pathways()

print("\n[COMMON ASSUMPTIONS]")

print(
    "Evaluation horizon:",
    assumptions.horizon_years,
    "years from enrollment"
)

print(
    "Discount rate:",
    percentage(assumptions.discount_rate)
)

print(
    "Alternative starting earnings:",
    money(assumptions.alternative_salary)
)

print(
    "Alternative earnings growth:",
    percentage(
        assumptions.alternative_salary_growth
    )
)

results = compare_pathways(
    pathways, assumptions
)

print("\n[PATHWAY COMPARISON]")

for row in results:

    print("\n" + "-" * 65)

    print(
        f"Rank {row['npv_rank']} | {row['name']}"
    )

    print(
        "Education duration:",
        row["duration"], "years"
    )

    print(
        "Education cost:",
        money(row["net_education_cost"])
    )

    print(
        "Expected career earnings:",
        money(row["expected_career_income"])
    )

    print(
        "Alternative earnings:",
        money(row["alternative_income"])
    )

    print("NPV:", money(row["npv"]))
    print("IRR:", percentage(row["irr"]))
    print("ROI:", percentage(row["roi"]))

    print(
        "Payback:",
        years(row["payback_period"])
    )

    print(
        "Discounted payback:",
        years(row["discounted_payback_period"])
    )

    print(
        "NPV difference vs direct university:",
        money(row["npv_difference_vs_first"])
    )


transfer = pathways[1]

experiments = [

    ("Baseline", transfer),

    (
        "Annual scholarship $5,000",
        replace(
            transfer,
            annual_scholarships=(5000,) * 4
        )
    ),

    (
        "Employment probability 80%",
        replace(
            transfer,
            employment_probability=0.8
        )
    ),

    (
        "One-year graduation delay",
        replace(
            transfer,
            graduation_delay=1,
            delay_annual_cost=80000
        )
    ),

    (
        "Starting salary 25% lower",
        replace(
            transfer,
            starting_salary=60000
        )
    ),

    (
        "Annual education inflation 5%",
        replace(
            transfer,
            cost_inflation=0.05
        )
    ),

]

baseline = evaluate_pathway(
    transfer, assumptions
)

print("\n[TRANSFER PATHWAY STRESS EXPERIMENTS]")

for label, pathway in experiments:

    row = evaluate_pathway(
        pathway, assumptions
    )

    difference = row["npv"] - baseline["npv"]

    print(
        f"{label:35s} | "
        f"NPV {money(row['npv']):>15s} | "
        f"Change {money(difference):>15s}"
    )


direct = evaluate_pathway(
    pathways[0], assumptions
)

assert (
    direct["net_education_cost"]
    - baseline["net_education_cost"]
) == 120000

print("\n[PASS] Direct cost savings identity")

assert abs(
    baseline["npv"]
    - direct["npv"]
    - (60000 + 60000 / 1.05)
) < 1e-6

print("[PASS] Discounted cost savings identity")

assert len({
    row["alternative_income"]
    for row in results
}) == 1

print("[PASS] Common alternative earnings")

assert len({
    row["horizon_years"]
    for row in results
}) == 1

print("[PASS] Common evaluation horizon")

print(
    "\nSynthetic financial assumptions only. "
    "Not verified tuition, employment probabilities "
    "or salary forecasts."
)

print("\nV10.2 demonstration complete.")
