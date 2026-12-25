"""BorderWise V11.1 financial accounting demonstration."""

from engine.capital_allocation import (
    CapitalAllocation,
    CapitalConstraints,
    allocate_capital,
    structural_funding_assessment,
    maximum_affordable_conversion
)

from data.customer_profiles import customer_portfolio


constraints = CapitalConstraints(
    minimum_home_reserve=100000,
    maximum_external_usd=5000,
    maximum_converted_usd=10000,
    maximum_advance_days=14
)

strategies = [
    CapitalAllocation("Baseline"),
    CapitalAllocation("Internal conversion", 2500),
    CapitalAllocation("External funding", external_usd=2500),
    CapitalAllocation("Combined allocation", 2500, 1000, 7),
    CapitalAllocation("Excessive conversion", 40000)
]

print("=" * 78)
print("BORDERWISE V11.1")
print("Capital Allocation and Accounting Intelligence")
print("=" * 78)

for strategy in strategies:
    r = allocate_capital(
        1200000, 5000, 32,
        strategy, constraints, 0.5, 500
    )

    print("\n" + "-" * 65)
    print(strategy.name)
    print(f"Feasible: {r['feasible']}")
    print(f"Home balance: TWD {r['home_after']:,.2f}")
    print(f"USD balance: ${r['usd_after']:,.2f}")
    print(f"Converted USD: ${r['converted_usd']:,.2f}")
    print(f"External capital: ${r['external_usd']:,.2f}")
    print(f"Conversion fees: TWD {r['conversion_fees_home']:,.2f}")
    print(f"Wealth change: ${r['wealth_change_usd']:,.2f}")

    if r["violations"]:
        print("Violations:", "; ".join(r["violations"]))

    assert abs(
        r["wealth_after_usd"]
        - r["wealth_before_usd"]
        - r["wealth_change_usd"]
    ) < 1e-8

print("\n[MAXIMUM AFFORDABLE CONVERSION]")

maximum = maximum_affordable_conversion(
    1200000, 32, 100000, 0.5, 500
)

print(f"Cash-based maximum: ${maximum:,.2f}")
print("Configured strategy maximum: $10,000.00")

print("\n[STRUCTURAL CUSTOMER FUNDING ASSESSMENT]")

for customer in customer_portfolio():

    r = structural_funding_assessment(
        customer["initial_home"],
        customer["initial_usd"],
        customer["events"],
        fx_mean_pct=customer["config"].fx_mean_pct,
        additional_usd=customer["config"].additional_usd
    )

    print("\n", customer["customer_id"], customer["name"])
    print(f"Resources upper bound: ${r['aggregate_usd_upper_bound']:,.2f}")
    print(f"Base obligations: ${r['base_obligations_usd']:,.2f}")
    print(f"Structural gap: ${r['structural_gap_lower_bound']:,.2f}")
    print(f"Diagnosis: {r['diagnosis']}")

print("\n[PASS] Capital accounting identities validated.")
print("V11.1 demonstration complete.")
