"""BorderWise V9.2 probabilistic macro demonstration."""

from time import perf_counter

from data.demo_profiles import taiwan_student
from engine.cashflow import CashEvent
from engine.monte_carlo import SimulationConfig
from engine.macro_stress import compare_macro_risk


def display(title, rows):

    print("\n" + "=" * 110)
    print(title)
    print("=" * 110)

    print(
        f"{'Scenario':<32}"
        f"{'Risk':>10}"
        f"{'Change pp':>12}"
        f"{'Mean gap':>14}"
        f"{'VaR95':>14}"
        f"{'CVaR95':>14}"
    )

    for row in rows:

        print(
            f"{row['scenario']:<32}"
            f"{row['financial_risk_probability']:>10.2%}"
            f"{row['risk_change_pp']:>+12.2f}"
            f"{row['expected_funding_gap']:>14,.2f}"
            f"{row['var95']:>14,.2f}"
            f"{row['cvar95']:>14,.2f}"
        )

    print("\n[PAIRED OUTCOME COMPARISON]")

    for row in rows:

        print(
            f"{row['scenario_id']} | "
            f"Worsened: {row['worsened_count']:,} | "
            f"Improved: {row['improved_count']:,} | "
            f"Unchanged: {row['unchanged_count']:,}"
        )

    print("\n[95% SAMPLING CONFIDENCE INTERVALS]")

    for row in rows:

        interval = row[
            "financial_risk_confidence_interval"
        ]

        print(
            f"{row['scenario_id']} | "
            f"{interval['lower']:.2%} - "
            f"{interval['upper']:.2%}"
        )


start = perf_counter()

profile = taiwan_student()

config = SimulationConfig(
    simulations=10000,
    seed=42
)

rows_a = compare_macro_risk(
    profile["initial_home"],
    profile["initial_usd"],
    profile["events"],
    config
)

display(
    "PROFILE A | ORIGINAL REFERENCE CUSTOMER",
    rows_a
)

events = list(profile["events"])

events.append(
    CashEvent(
        "2027-02-01",
        "Future family contribution",
        "home_income",
        200000
    )
)

rows_b = compare_macro_risk(
    profile["initial_home"],
    profile["initial_usd"],
    events,
    config,
    funding_event_names=[
        "Future family contribution"
    ]
)

display(
    "PROFILE B | FUTURE FUNDING EXPOSURE",
    rows_b
)

print("\n[VALIDATION]")

assert round(
    rows_a[0]["financial_risk_probability"] * 100,
    2
) == 69.36

print("[PASS] V8 reference probability preserved")

assert rows_a[5]["risk_change_pp"] == 0
print("[PASS] Existing savings preserved")

assert rows_b[5]["affected_funding_events"] == 1
print("[PASS] Future funding exposure recognized")

assert rows_a[4]["financial_risk_probability"] == 1
print("[PASS] Banking disruption detected")

assert rows_a[7]["financial_risk_probability"] == 1
print("[PASS] Severe combined crisis detected")

for row in rows_a + rows_b:

    assert (
        row["worsened_count"]
        + row["improved_count"]
        + row["unchanged_count"]
    ) == config.simulations

print("[PASS] Paired scenario accounting")

print(
    "\nReported financial trajectories: "
    f"{(len(rows_a) + len(rows_b)) * config.simulations:,}"
)

print(
    "Execution time: "
    f"{perf_counter() - start:.3f} seconds"
)

print(
    "\nProbabilities are conditional on hypothetical "
    "economic environments, not forecasts of those "
    "environments occurring."
)

print("\nV9.2 demonstration complete.")
