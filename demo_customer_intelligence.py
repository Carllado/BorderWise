"""BorderWise V8.3 customer simulation laboratory."""

from time import perf_counter

from engine.customer_intelligence import evaluate_portfolio


start = perf_counter()

result = evaluate_portfolio(
    simulations=10000,
    seed=42
)

elapsed = perf_counter() - start

print("=" * 80)
print("BORDERWISE V8.3 | CUSTOMER SIMULATION LAB")
print("=" * 80)

print(f"Customers: {result['customer_count']}")
print(f"Scenarios per customer: {result['simulations_per_customer']:,}")
print(f"Seed: {result['seed']}")
print(f"Execution time: {elapsed:.3f} seconds")

print("\n[1] CUSTOMER FINANCIAL RISK")

for row in result["customers"]:
    print(
        f"\n{row['customer_id']} | "
        f"{row['name']} | {row['currency']}"
    )

    print(f"  Risk: {row['risk_probability']:.2%}")
    print(f"  Classification: {row['risk_class']}")

    print(
        f"  Expected maximum gap: "
        f"${row['expected_funding_gap']:,.2f}"
    )

    print(f"  VaR95: ${row['var95']:,.2f}")
    print(f"  CVaR95: ${row['cvar95']:,.2f}")
    print(f"  Diagnosis: {row['diagnosis']}")

    print(
        f"  Residual risk: "
        f"{row['residual_risk_probability']:.2%}"
    )

print("\n[2] CUSTOMER STRATEGY COMPARISON")

for row in result["customers"]:
    print(
        f"\n{row['customer_id']} | "
        f"{row['lowest_risk_strategy']}"
    )

    print(
        f"  Risk: {row['risk_probability']:.2%}"
        f" -> {row['strategy_risk_probability']:.2%}"
    )

    print(
        f"  Reduction: "
        f"{row['strategy_risk_reduction_pp']:.2f} pp"
    )

    print(
        f"  Additional USD required: "
        f"${row['strategy_additional_usd']:,.2f}"
    )

    print(
        f"  Transfer advance: "
        f"{row['strategy_advance_days']} days"
    )

print("\n[3] RISK CLASS DISTRIBUTION")

for level, count in result["risk_class_counts"].items():
    print(f"  {level}: {count}")

print("\n[4] HYPOTHESIS VALIDATION")

for row in result["customers"]:

    expected = row["expected_driver"]

    if expected is None:
        status = "EXPLORATORY"
    elif expected == row["diagnosis"]:
        status = "MATCH"
    else:
        status = "REVIEW"

    print(
        f"{row['customer_id']} | {status} | "
        f"Expected: {expected} | "
        f"Observed: {row['diagnosis']}"
    )

print("\n[5] SYNTHETIC PORTFOLIO SUMMARY")

print(
    f"Equal-weight baseline risk: "
    f"{result['equal_weight_mean_risk']:.2%}"
)

print(
    f"Equal-weight lowest strategy risk: "
    f"{result['equal_weight_strategy_risk']:.2%}"
)

print(
    "\nSynthetic portfolio averages are not "
    "population-level estimates."
)

print(
    "Lowest-risk strategies are not necessarily "
    "affordable or feasible."
)

print("\nV8.3 demonstration complete.")
print("=" * 80)
