"""BorderWise V11.3 customer capital research experiment."""

import json
import csv
from pathlib import Path
from time import perf_counter

from engine.customer_capital import evaluate_capital_portfolio


OUTPUT = Path("docs/validation/v11_3")
OUTPUT.mkdir(parents=True, exist_ok=True)

print("=" * 80)
print("BORDERWISE V11.3")
print("Customer Capital Optimization Laboratory")
print("=" * 80)

start = perf_counter()

result = evaluate_capital_portfolio(
    simulations=1000,
    seed=42,
    reserve_usd=3125,
    maximum_external_usd=5000,
    risk_target=0.05,
    reserve_breach_limit=0.05
)

elapsed = perf_counter() - start


def pct(value):
    return "N/A" if value is None else f"{value:.2%}"


def usd(value):
    return "N/A" if value is None else f"${value:,.2f}"


def write_csv(filename, rows):
    if not rows:
        return

    fields = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with (OUTPUT / filename).open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


print("\n[PORTFOLIO SUMMARY]")

for key, value in result.items():
    if key == "customers":
        continue

    if key.startswith("equal_weight"):
        print(f"{key}: {pct(value)}")
    else:
        print(f"{key}: {value}")

print(f"Runtime: {elapsed:.3f} seconds")

summary_rows = []
allocation_rows = []
pareto_rows = []

for customer in result["customers"]:

    print("\n" + "-" * 75)

    print(
        customer["customer_id"],
        customer["name"]
    )

    print("Diagnosis:", customer["diagnosis"])

    print(
        "Baseline financial risk:",
        pct(customer["baseline_risk"])
    )

    print(
        "Lowest financial risk:",
        pct(customer["lowest_risk"])
    )

    print(
        "Best internal-only risk:",
        pct(customer["best_internal_only_risk"])
    )

    print(
        "Reserve risk at lowest financial risk:",
        pct(customer["lowest_risk_reserve_probability"])
    )

    print(
        "Minimum qualifying external funding:",
        usd(customer["minimum_external_usd"])
    )

    print(
        "Structural funding gap:",
        usd(
            customer["structural_assessment"][
                "structural_gap_lower_bound"
            ]
        )
    )

    print(
        "Targets achievable:",
        customer["target_achievable"]
    )

    print(
        "Qualifying allocations:",
        customer["qualifying_count"]
    )

    print(
        "Pareto-efficient allocations:",
        customer["pareto_count"]
    )

    best = customer["lowest_risk_strategy"]

    if best is not None:
        print("Lowest-risk allocation:", best["allocation"])
        print("CVaR95:", usd(best["cvar95"]))

    selected = customer["minimum_funding_strategy"]

    if selected is not None:
        print("Minimum-funding allocation:", selected["allocation"])

    summary = {
        k: v for k, v in customer.items()
        if not isinstance(v, (dict, list))
    }

    summary["structural_gap_lower_bound"] = (
        customer["structural_assessment"][
            "structural_gap_lower_bound"
        ]
    )

    summary_rows.append(summary)

    for row in customer["optimization"]["results"]:
        allocation_rows.append({
            "customer_id": customer["customer_id"],
            "currency": customer["currency"],
            **row
        })

    for row in customer["optimization"]["pareto_frontier"]:
        pareto_rows.append({
            "customer_id": customer["customer_id"],
            "currency": customer["currency"],
            **row
        })


write_csv("customer_capital_summary.csv", summary_rows)
write_csv("capital_allocation_matrix.csv", allocation_rows)
write_csv("capital_pareto_frontier.csv", pareto_rows)

with (OUTPUT / "validation_report.json").open("w") as file:
    json.dump(result, file, indent=2, allow_nan=False)

print("\n[VALIDATION]")

assert result["customer_count"] == 6
assert result["candidate_count"] == 576

assert result["reported_trajectories"] == (
    result["feasible_count"] * result["simulations_per_candidate"]
)

assert result["structurally_underfunded_customers"] == 1

print("[PASS] Portfolio accounting identities.")
print("[PASS] Structural funding classification.")
print("[PASS] Research reports exported.")

print("\n[OUTPUT FILES]")

for path in sorted(OUTPUT.iterdir()):
    print(f"{path.name}: {path.stat().st_size:,} bytes")

print("\nV11.3 research experiment complete.")
