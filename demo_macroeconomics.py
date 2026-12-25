"""BorderWise V9.1 macroeconomic demonstration."""

from time import perf_counter

from data.demo_profiles import taiwan_student
from engine.cashflow import CashEvent
from engine.macroeconomics import compare_macro_scenarios


def display(title, rows):

    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)

    print(
        f"{'Scenario':<34}"
        f"{'Max gap':>13}"
        f"{'Extra gap':>13}"
        f"{'Ending USD':>13}"
        f"{'Failures':>10}"
        f"{'Status':>12}"
    )

    for row in rows:

        print(
            f"{row['scenario']:<34}"
            f"${row['maximum_shortfall']:>12,.2f}"
            f"${row['additional_shortfall']:>12,.2f}"
            f"${row['ending_usd']:>12,.2f}"
            f"{row['failed_transfers']:>10}"
            f"{row['status']:>12}"
        )

    print("\n[ECONOMIC TRANSMISSION]")

    for row in rows:

        print(
            f"{row['scenario_id']} | "
            f"FX {row['fx_shock_pct']:+.0f}% | "
            f"Expenses {row['expense_shock_pct']:+.0f}% | "
            f"Funding {row['funding_shock_pct']:+.0f}% | "
            f"Delay {row['transfer_delay_days']}d | "
            f"Funding events affected: "
            f"{row['affected_funding_events']}"
        )

        if (
            row["funding_shock_pct"] != 0
            and not row["funding_shock_applied"]
        ):

            print(
                "  NOTE: No designated future funding "
                "events were available to stress."
            )


start = perf_counter()

profile = taiwan_student()

base_rows = compare_macro_scenarios(
    profile["initial_home"],
    profile["initial_usd"],
    profile["events"]
)

display(
    "PROFILE A | ORIGINAL TAIWAN REFERENCE CUSTOMER",
    base_rows
)

future_events = list(profile["events"])

future_events.append(
    CashEvent(
        "2027-02-01",
        "Future family contribution",
        "home_income",
        200000
    )
)

funding_rows = compare_macro_scenarios(
    profile["initial_home"],
    profile["initial_usd"],
    future_events,
    funding_event_names=[
        "Future family contribution"
    ]
)

display(
    "PROFILE B | FUTURE FAMILY FUNDING EXPOSURE",
    funding_rows
)

print("\n[VALIDATION]")

assert base_rows[0]["maximum_shortfall"] == 700
print("[PASS] Original reference gap preserved")

assert not base_rows[5]["funding_shock_applied"]
print("[PASS] Existing savings not reduced by recession")

assert funding_rows[5]["funding_shock_applied"]
print("[PASS] Future family contribution stressed")

assert funding_rows[5]["affected_funding_events"] == 1
print("[PASS] Explicit funding exposure identified")

assert (
    funding_rows[0]["ending_home"]
    - funding_rows[5]["ending_home"]
) == 60000

print("[PASS] NT$60,000 recession funding impact")

print(
    f"\nExecution time: "
    f"{perf_counter() - start:.4f} seconds"
)

print(
    "\nHypothetical economic scenarios, "
    "not economic forecasts."
)

print("\nV9.1 demonstration complete.")
