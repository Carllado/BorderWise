"""BorderWise V8.2 risk factor attribution demo."""

from time import perf_counter

from data.demo_profiles import taiwan_student
from engine.monte_carlo import SimulationConfig
from engine.risk_attribution import analyze_risk_factors


profile = taiwan_student()

config = SimulationConfig(
    simulations=10000,
    seed=42
)

start = perf_counter()

result = analyze_risk_factors(
    profile["initial_home"],
    profile["initial_usd"],
    profile["events"],
    config
)

elapsed = perf_counter() - start

print("=" * 76)
print("BORDERWISE V8.2 | RISK FACTOR ATTRIBUTION")
print("=" * 76)

print(f"Profile: {profile['name']}")
print(f"Scenarios per experiment: {result['simulations']:,}")
print(f"Random seed: {result['seed']}")
print(f"Execution time: {elapsed:.3f} seconds")

print("\n[1] CONTROLLED FINANCIAL EXPERIMENTS")

print(
    f"{'Experiment':<27}"
    f"{'Risk':>10}"
    f"{'Reduction':>13}"
    f"{'Mean gap':>14}"
)

for row in result["experiments"]:
    print(
        f"{row['factor']:<27}"
        f"{row['financial_risk_probability']:>10.2%}"
        f"{row['risk_reduction_pp']:>10.2f} pp"
        f"${row['expected_funding_gap']:>13,.2f}"
    )

print("\n[2] RISK FACTOR RANKING")

for rank, row in enumerate(
    result["ranked_factors"], start=1
):
    print(
        f"{rank}. {row['factor']}: "
        f"{row['risk_reduction_pp']:+.2f} pp"
    )

print("\n[3] TAIL RISK ANALYSIS")

for row in result["experiments"]:
    print(
        f"{row['factor']:<27}"
        f"CVaR95: ${row['cvar95']:>10,.2f}"
        f" | Reduction: "
        f"${row['cvar95_reduction']:>10,.2f}"
    )

print("\n[4] PAIRED CUSTOMER OUTCOMES")

for row in result["experiments"]:
    print(
        f"{row['factor']:<27}"
        f"Improved: {row['improved_count']:>5,}"
        f" | Worsened: {row['worsened_count']:>5,}"
        f" | Unchanged: {row['unchanged_count']:>5,}"
    )

print("\n[5] FINANCIAL DIAGNOSIS")

print(
    "Dominant modeled risk factor: "
    f"{result['dominant_factor']}"
)

print(
    "Residual risk after neutralizing all factors: "
    f"{result['residual_risk_probability']:.2%}"
)

print(
    "\nIndividual risk reductions may overlap. "
    "They are not additive causal shares."
)

print("\nV8.2 demonstration complete.")
print("=" * 76)
