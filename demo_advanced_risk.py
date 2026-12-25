"""BorderWise V8.1 advanced risk demonstration."""

from time import perf_counter

from data.demo_profiles import taiwan_student

from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)

from engine.advanced_risk import analyze_simulation


profile = taiwan_student()

config = SimulationConfig(
    simulations=10000,
    seed=42
)

start = perf_counter()

simulation = simulate_risk(
    profile["initial_home"],
    profile["initial_usd"],
    profile["events"],
    config
)

risk = analyze_simulation(simulation)

elapsed = perf_counter() - start

print("=" * 65)
print("BORDERWISE V8.1 | ADVANCED RISK INTELLIGENCE")
print("=" * 65)

print(f"Profile: {profile['name']}")
print(f"Simulations: {risk['simulations']:,}")
print(f"Random seed: {config.seed}")
print(f"Execution time: {elapsed:.3f} seconds")

print("\n[1] FINANCIAL RISK PROBABILITIES")

for key in [
    "shortfall_probability",
    "transfer_failure_probability",
    "financial_risk_probability",
    "fully_funded_probability"
]:
    print(
        f"{key:40s}"
        f"{risk[key]:>12.2%}"
    )

print("\n[2] FUNDING GAP SEVERITY")

for key in [
    "expected_funding_gap",
    "conditional_funding_gap",
    "worst_funding_gap"
]:
    print(
        f"{key:40s}"
        f"${risk[key]:>12,.2f}"
    )

print("\n[3] TAIL RISK")

print(
    f"{'Confidence':<15}"
    f"{'VaR':>18}"
    f"{'CVaR':>18}"
)

for level in [90, 95, 99]:
    print(
        f"{level}%{'':<12}"
        f"${risk[f'var{level}']:>17,.2f}"
        f"${risk[f'cvar{level}']:>17,.2f}"
    )

print("\n[4] STATISTICAL CONFIDENCE")

for key in [
    "shortfall_confidence_interval",
    "transfer_failure_confidence_interval",
    "financial_risk_confidence_interval"
]:
    interval = risk[key]

    print(
        f"{key:40s}"
        f"{interval['lower']:.2%}"
        f" - {interval['upper']:.2%}"
    )

print("\n[5] SEVERITY DISTRIBUTION")

for row in risk["severity_distribution"]:
    print(
        f"{row['category']:25s}"
        f"{row['count']:>8,}"
        f"{row['probability']:>12.2%}"
    )

print("\n[6] RISK OVERLAP")

for key, value in risk["risk_overlap"].items():
    print(f"{key:30s}{value:>12.2%}")

print("\n[7] TAIL LOSS CONCENTRATION")

print(
    "Share of expected funding gap "
    "from worst 5% of outcomes: "
    f"{risk['tail_loss_concentration_pct']:.2f}%"
)

print("\n[8] CROSS-ENGINE VALIDATION")

checks = {
    "Expected gap matches V4":
        abs(
            risk["expected_funding_gap"]
            - simulation["mean_shortfall"]
        ) < 1e-8,

    "Conditional gap matches V4":
        abs(
            risk["conditional_funding_gap"]
            - simulation["conditional_mean_shortfall"]
        ) < 1e-8,

    "VaR95 matches V4":
        risk["var95"] == simulation["p95_shortfall"],

    "CVaR95 is at least VaR95":
        risk["cvar95"] >= risk["var95"] - 1e-8,

    "Risk probabilities sum to one":
        abs(
            risk["financial_risk_probability"]
            + risk["fully_funded_probability"]
            - 1
        ) < 1e-8,

    "Risk overlap sums to one":
        abs(
            sum(risk["risk_overlap"].values()) - 1
        ) < 1e-8
}

for name, passed in checks.items():
    print(f"[{'PASS' if passed else 'FAIL'}] {name}")

assert all(checks.values())

print("\nV8.1 validation complete.")
print("=" * 65)
