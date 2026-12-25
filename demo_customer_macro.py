"""BorderWise V9.3 full synthetic customer macro validation."""

from pathlib import Path
from time import perf_counter
import json

import pandas as pd

from engine.customer_macro import evaluate_macro_portfolio


start = perf_counter()

print("BORDERWISE V9.3")
print("Customer Macroeconomic Validation")
print("Running six customers across nine environments...\n")

portfolio = evaluate_macro_portfolio(
    simulations=10000,
    seed=42,
    risk_threshold=0.05
)

matrix = pd.DataFrame(portfolio["matrix"])

risk_matrix = matrix.pivot(
    index="customer_id",
    columns="scenario_id",
    values="financial_risk_probability"
)

gap_matrix = matrix.pivot(
    index="customer_id",
    columns="scenario_id",
    values="expected_funding_gap"
)

tail_matrix = matrix.pivot(
    index="customer_id",
    columns="scenario_id",
    values="cvar95"
)

print("=" * 110)
print("CUSTOMER FINANCIAL RISK MATRIX")
print("=" * 110)

print(
    risk_matrix.to_string(
        float_format=lambda x: f"{x:.2%}"
    )
)

print("\n" + "=" * 110)
print("EXPECTED MAXIMUM FUNDING GAP MATRIX | USD")
print("=" * 110)

print(
    gap_matrix.to_string(
        float_format=lambda x: f"{x:,.2f}"
    )
)

print("\n" + "=" * 110)
print("CVaR95 MATRIX | USD")
print("=" * 110)

print(
    tail_matrix.to_string(
        float_format=lambda x: f"{x:,.2f}"
    )
)

print("\n" + "=" * 110)
print("INDIVIDUAL CUSTOMER DIAGNOSIS")
print("=" * 110)

for row in portfolio["customers"]:

    print(f"\n{row['customer_id']} | {row['name']}")

    print(
        f"Baseline risk: "
        f"{row['baseline_risk']:.2%}"
    )

    print(
        f"Worst adverse scenario: "
        f"{row['worst_adverse_scenario']}"
    )

    print(
        f"Worst modeled risk: "
        f"{row['worst_risk']:.2%}"
    )

    print(
        f"Maximum risk increase: "
        f"{row['maximum_risk_increase_pp']:.2f} pp"
    )

    print(
        f"Maximum expected gap increase: "
        f"${row['maximum_expected_gap_increase']:,.2f}"
    )

    print(
        f"Worst tail scenario: "
        f"{row['worst_tail_scenario']}"
    )

    print(
        f"Maximum CVaR95: "
        f"${row['maximum_cvar95']:,.2f}"
    )

    print(
        f"Resilience score: "
        f"{row['resilience_score']:.2f}/100"
    )

    print(
        f"Environments meeting threshold: "
        f"{row['safe_scenario_count']}/9"
    )

print("\n" + "=" * 110)
print("ECONOMIC ENVIRONMENT SUMMARY")
print("=" * 110)

print(
    f"{'Scenario':<32}"
    f"{'Mean risk':>12}"
    f"{'Mean gap':>15}"
    f"{'Mean CVaR':>15}"
    f"{'Above 5%':>12}"
)

for row in portfolio["scenario_summary"]:

    print(
        f"{row['scenario']:<32}"
        f"{row['equal_weight_mean_risk']:>12.2%}"
        f"{row['equal_weight_mean_expected_gap']:>15,.2f}"
        f"{row['equal_weight_mean_cvar95']:>15,.2f}"
        f"{row['customers_above_threshold']:>10}/6"
    )

print("\n[PORTFOLIO SUMMARY]")

print(
    f"Equal-weight baseline risk: "
    f"{portfolio['equal_weight_baseline_risk']:.2%}"
)

print(
    f"Mean scenario resilience score: "
    f"{portfolio['equal_weight_mean_resilience']:.2f}/100"
)

print(
    f"Customer-environment combinations: "
    f"{portfolio['combination_count']}"
)

print(
    f"Reported financial trajectories: "
    f"{portfolio['reported_trajectories']:,}"
)

print("\n[VALIDATION]")

assert portfolio["customer_count"] == 6
print("[PASS] Six synthetic customers evaluated")

assert portfolio["scenario_count"] == 9
print("[PASS] Nine economic environments evaluated")

assert portfolio["combination_count"] == 54
print("[PASS] 54 unique combinations evaluated")

assert portfolio["reported_trajectories"] == 540000
print("[PASS] 540,000 reported trajectories")

assert round(
    portfolio["customers"][0]["baseline_risk"] * 100,
    2
) == 69.36

print("[PASS] Original reference probability preserved")

assert len(risk_matrix) == 6
assert len(risk_matrix.columns) == 9

print("[PASS] Complete risk matrix")

output = Path("docs/validation/v9_3")
output.mkdir(parents=True, exist_ok=True)

matrix.to_csv(
    output / "customer_macro_matrix.csv",
    index=False
)

risk_matrix.to_csv(
    output / "risk_probability_matrix.csv"
)

gap_matrix.to_csv(
    output / "expected_gap_matrix.csv"
)

tail_matrix.to_csv(
    output / "cvar95_matrix.csv"
)

pd.DataFrame(
    portfolio["scenario_summary"]
).to_csv(
    output / "economic_environment_summary.csv",
    index=False
)

pd.DataFrame([
    {
        key: value
        for key, value in customer.items()
        if key != "scenarios"
    }
    for customer in portfolio["customers"]
]).to_csv(
    output / "customer_resilience_summary.csv",
    index=False
)

with (output / "validation_report.json").open("w") as file:

    json.dump(
        portfolio,
        file,
        indent=2,
        allow_nan=False
    )

print(f"\n[PASS] Seven validation reports exported to {output}")

print(
    f"Total execution time: "
    f"{perf_counter() - start:.3f} seconds"
)

print(
    "\nSynthetic customer experiments validate model "
    "behavior, not real-world predictive accuracy, "
    "population risk or commercial demand."
)

print(
    "Resilience scores count equally weighted test "
    "environments meeting the selected risk threshold."
)

print("\nV9.3 demonstration complete.")
