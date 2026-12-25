"""BorderWise V11.2 optimization demonstration."""

from time import perf_counter

from data.demo_profiles import taiwan_student

from engine.capital_allocation import CapitalConstraints

from engine.capital_optimization import optimize_capital

from engine.monte_carlo import SimulationConfig


profile = taiwan_student()

constraints = CapitalConstraints(
    minimum_home_reserve=100000,
    maximum_external_usd=5000,
    maximum_converted_usd=10000,
    maximum_advance_days=14
)

config = SimulationConfig(
    simulations=1000,
    seed=42
)

print("=" * 80)
print("BORDERWISE V11.2")
print("Constrained Capital Optimization Intelligence")
print("=" * 80)

start = perf_counter()

result = optimize_capital(
    profile["initial_home"],
    profile["initial_usd"],
    profile["events"],
    exchange_rate=32,
    constraints=constraints,
    config=config,
    markup_pct=0.5,
    fixed_fee=500,
    risk_target=0.05,
    reserve_breach_limit=0.05
)

elapsed = perf_counter() - start

print("\n[EXPERIMENT SUMMARY]")

for key in [
    "candidate_count",
    "feasible_count",
    "infeasible_count",
    "qualifying_count",
    "simulations_per_candidate",
    "reported_trajectories",
    "target_achievable"
]:
    print(f"{key}: {result[key]}")

print(f"Runtime: {elapsed:.3f} seconds")

print(
    "Pareto-efficient strategies:",
    len(result["pareto_frontier"])
)


def show_strategy(title, row):
    print("\n" + "-" * 70)
    print(title)

    if row is None:
        print("No qualifying allocation found.")
        return

    print(row["allocation"])
    print(f"Converted USD: ${row['converted_usd']:,.2f}")
    print(f"External USD: ${row['external_usd']:,.2f}")
    print(f"Advance days: {row['advance_days']}")

    if not row["simulated"]:
        print("Allocation infeasible.")
        return

    print(
        "Financial risk: "
        f"{row['financial_risk_probability']:.2%}"
    )

    print(
        "Reserve breach probability: "
        f"{row['reserve_breach_probability']:.2%}"
    )

    print(
        "Expected funding gap: "
        f"${row['expected_funding_gap']:,.2f}"
    )

    print(f"CVaR95: ${row['cvar95']:,.2f}")

    print(
        "Mean total fees: "
        f"${row['mean_total_fees_usd']:,.2f}"
    )

    print(
        "Worst home balance: "
        f"TWD {row['worst_home_balance']:,.2f}"
    )

    print(
        "Mean ending home balance: "
        f"TWD {row['mean_ending_home']:,.2f}"
    )

    print(f"Meets targets: {row['meets_targets']}")


show_strategy("BASELINE", result["baseline"])

show_strategy(
    "LOWEST MODELED FINANCIAL RISK",
    result["lowest_risk_strategy"]
)

show_strategy(
    "MINIMUM EXTERNAL FUNDING WITHIN RISK TARGETS",
    result["minimum_funding_strategy"]
)

print("\n[TOP 10 LOWEST-RISK ALLOCATIONS]")

rows = sorted(
    [r for r in result["results"] if r["simulated"]],
    key=lambda r: (
        r["financial_risk_probability"],
        r["reserve_breach_probability"],
        r["external_usd"],
        r["converted_usd"]
    )
)

print(
    f"{'Convert':>10} {'External':>10} "
    f"{'Days':>6} {'Risk':>10} "
    f"{'Reserve':>10} {'CVaR95':>12}"
)

for row in rows[:10]:
    print(
        f"{row['converted_usd']:>10,.0f} "
        f"{row['external_usd']:>10,.0f} "
        f"{row['advance_days']:>6} "
        f"{row['financial_risk_probability']:>10.2%} "
        f"{row['reserve_breach_probability']:>10.2%} "
        f"{row['cvar95']:>12,.2f}"
    )

print("\n[VALIDATION]")

assert result["candidate_count"] == 96

assert result["candidate_count"] == (
    result["feasible_count"]
    + result["infeasible_count"]
)

assert result["reported_trajectories"] == (
    result["feasible_count"] * config.simulations
)

if result["target_achievable"]:
    assert result["minimum_funding_strategy"]["meets_targets"]

print("[PASS] Optimization accounting and selection identities.")
print("V11.2 demonstration complete.")
