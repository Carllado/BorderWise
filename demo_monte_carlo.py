from time import perf_counter

from data.demo_profiles import taiwan_student
from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)


profile = taiwan_student()
config = SimulationConfig(simulations=10000)

start = perf_counter()

result = simulate_risk(
    profile["initial_home"],
    profile["initial_usd"],
    profile["events"],
    config
)

elapsed = perf_counter() - start

print("=" * 76)
print("BORDERWISE V4.0 | MONTE CARLO RISK INTELLIGENCE")
print("BW-DEMO-003 | Taiwan -> United States")
print("=" * 76)

print(f"Simulations:           {result['simulations']:,}")
print(f"Random seed:           {result['seed']}")
print(f"Execution time:        {elapsed:.3f}s")

print("\nMODEL ASSUMPTIONS")
print("-" * 76)

print(f"FX mean shock:         {config.fx_mean_pct:.1f}%")
print(f"FX standard deviation: {config.fx_std_pct:.1f}%")
print(f"Emergency probability: {config.emergency_probability:.1%}")
print(f"Maximum transfer delay: {config.max_transfer_delay} days")

print("\nPROBABILISTIC RISK ASSESSMENT")
print("-" * 76)

print(f"Shortfall probability: {result['shortfall_probability']:.2%}")
print(f"Transfer failure risk: {result['transfer_failure_probability']:.2%}")
print(f"Combined risk:         {result['financial_risk_probability']:.2%}")
print(f"Fully funded:          {result['fully_funded_probability']:.2%}")

print("\nFINANCIAL RESILIENCE")
print("-" * 76)

print(f"Mean maximum gap:      ${result['mean_shortfall']:,.2f}")
print(f"Mean gap when at risk: ${result['conditional_mean_shortfall']:,.2f}")
print(f"P50 funding gap:       ${result['p50_shortfall']:,.2f}")
print(f"P90 funding gap:       ${result['p90_shortfall']:,.2f}")
print(f"P95 funding gap:       ${result['p95_shortfall']:,.2f}")
print(f"P99 funding gap:       ${result['p99_shortfall']:,.2f}")
print(f"Worst simulated gap:   ${result['worst_shortfall']:,.2f}")

print("\nRESERVE SENSITIVITY ANALYSIS")
print("-" * 76)

from dataclasses import replace

print(f"{'Extra USD':>14} {'Shortfall risk':>18} {'P95 gap':>18}")

for reserve in [0, 700, 2500, 5000, 10000, 22000, 25000]:
    scenario = simulate_risk(
        profile["initial_home"],
        profile["initial_usd"],
        profile["events"],
        replace(config, additional_usd=reserve)
    )

    print(
        f"${reserve:>13,.0f} "
        f"{scenario['shortfall_probability']:>17.2%} "
        f"${scenario['p95_shortfall']:>17,.2f}"
    )

print("=" * 76)
print("Illustrative assumptions, not calibrated forecasts.")
print("Not a live banking or financial advisory service.")
