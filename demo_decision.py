"""Demonstration of BorderWise financial decision intelligence."""

from time import perf_counter

from data.demo_profiles import taiwan_student
from engine.monte_carlo import SimulationConfig
from engine.decision import (
    compare_strategies,
    pareto_frontier
)


profile = taiwan_student()

config = SimulationConfig()

start = perf_counter()

rows = compare_strategies(
    profile["initial_home"],
    profile["initial_usd"],
    profile["events"],
    config
)

elapsed = perf_counter() - start

print("=" * 112)
print("BORDERWISE V5.0 | FINANCIAL DECISION INTELLIGENCE")
print("BW-DEMO-004 | Taiwan -> United States")
print("=" * 112)

print(f"Simulations per strategy: {config.simulations:,}")
print(f"Random seed: {config.seed}")
print(f"Execution time: {elapsed:.3f}s")
print()

print(
    f"{'Strategy':<29}"
    f"{'Early':>7}"
    f"{'Extra USD':>12}"
    f"{'Gap risk':>11}"
    f"{'Total risk':>12}"
    f"{'P95 gap':>13}"
    f"{'Reduction':>12}"
)

print("-" * 112)

for row in rows:
    print(
        f"{row['strategy']:<29}"
        f"{row['advance_days']:>6}d"
        f"${row['additional_usd']:>11,.0f}"
        f"{row['shortfall_probability']:>11.2%}"
        f"{row['financial_risk_probability']:>12.2%}"
        f"${row['p95_shortfall']:>12,.2f}"
        f"{row['risk_reduction_pp']:>9.2f} pp"
    )

print("=" * 112)
print("NONDOMINATED STRATEGIES")
print("=" * 112)

for row in pareto_frontier(rows):
    print(
        f"- {row['strategy']}: "
        f"{row['financial_risk_probability']:.2%} risk, "
        f"${row['additional_usd']:,.0f} additional USD, "
        f"{row['advance_days']} days earlier"
    )

print()
print("Risk reduction is measured in percentage points.")
print("Additional USD represents extra available capital.")
print("Earlier funding must be available on the revised date.")
print("Illustrative scenarios, not calibrated forecasts.")
