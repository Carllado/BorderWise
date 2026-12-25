"""BorderWise V10.1 reference investment experiment."""

from engine.investment_math import (
    analyze_investment,
    break_even_annual_benefit,
    net_present_value
)


def percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2%}"


def period(value):

    if value is None:
        return "Not reached / unsupported"

    return f"{value:.2f} years"


costs = [-50000] * 4 + [0]
benefits = [40000] * 10

cashflows = costs + benefits

discount_rate = 0.05

result = analyze_investment(
    cashflows,
    discount_rate
)

break_even = break_even_annual_benefit(
    costs,
    discount_rate,
    first_benefit_year=5,
    benefit_years=10
)

print("=" * 72)
print("BORDERWISE V10.1")
print("Education Investment Mathematics")
print("=" * 72)

print("\n[REFERENCE ASSUMPTIONS]")
print("Education duration: 4 years")
print("Annual education investment: $50,000")
print("Total education investment: $200,000")
print("Annual incremental earnings: $40,000")
print("Post-graduation horizon: 10 years")
print("First earnings payment: Year 5")
print("Discount rate: 5.00%")

print("\n[INVESTMENT INTELLIGENCE]")

for key, label in [
    ("nominal_cost", "Nominal investment"),
    ("nominal_benefit", "Nominal benefits"),
    ("present_value_cost", "PV of investment"),
    ("present_value_benefit", "PV of benefits"),
    ("npv", "Net present value")
]:

    print(f"{label:<35}${result[key]:>15,.2f}")

print(
    f"{'Internal rate of return':<35}"
    f"{percentage(result['irr']):>16}"
)

print(
    f"{'Return on investment':<35}"
    f"{percentage(result['roi']):>16}"
)

print(
    f"{'Profitability index':<35}"
    f"{result['profitability_index']:>15.4f}x"
)

print(
    f"{'Payback period':<35}"
    f"{period(result['payback_period']):>16}"
)

print(
    f"{'Discounted payback':<35}"
    f"{period(result['discounted_payback_period']):>16}"
)

print(
    f"{'Annual break-even benefit':<35}"
    f"${break_even:>15,.2f}"
)

print("\n[DISCOUNT RATE SENSITIVITY]")

for rate in [0, 0.03, 0.05, 0.08, 0.10, 0.15]:

    npv = net_present_value(cashflows, rate)

    print(
        f"Discount rate {rate:>6.1%}"
        f" | NPV ${npv:>12,.2f}"
    )

print("\n[ANNUAL CASH FLOW TABLE]")

print(
    f"{'Year':>4}"
    f"{'Nominal':>15}"
    f"{'Discounted':>15}"
    f"{'Cumulative':>15}"
    f"{'Discounted cum.':>18}"
)

for year, value in enumerate(cashflows):

    print(
        f"{year:>4}"
        f"{value:>15,.2f}"
        f"{result['discounted_cashflows'][year]:>15,.2f}"
        f"{result['cumulative_cashflows'][year]:>15,.2f}"
        f"{result['cumulative_discounted_cashflows'][year]:>18,.2f}"
    )

print("\n[VALIDATION]")

assert result["nominal_cost"] == 200000
print("[PASS] Education investment accounting")

assert result["nominal_benefit"] == 400000
print("[PASS] Incremental earnings accounting")

assert abs(result["roi"] - 1.0) < 1e-10
print("[PASS] ROI identity")

assert abs(
    net_present_value(
        cashflows,
        result["irr"]
    )
) < 1e-6

print("[PASS] IRR and NPV identity")

assert abs(
    net_present_value(
        costs + [break_even] * 10,
        discount_rate
    )
) < 1e-6

print("[PASS] Break-even benefit identity")

assert abs(
    result["npv"]
    - result["present_value_benefit"]
    + result["present_value_cost"]
) < 1e-6

print("[PASS] Discounted accounting identity")

print(
    "\nIllustrative financial assumptions only. "
    "Not institutional pricing, salary forecasts "
    "or guaranteed education returns."
)

print("\nV10.1 demonstration complete.")
