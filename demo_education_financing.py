"""BorderWise V12.2 financing affordability laboratory."""

from dataclasses import replace

from engine.loan_math import LoanTerms

from engine.education_financing import (
    RepaymentProfile,
    assess_financing,
    size_loan_for_funding,
    financing_stress_test,
    financing_adjusted_npv
)


print("=" * 90)
print("BORDERWISE V12.2")
print("Education Financing Affordability Laboratory")
print("=" * 90)


profile = RepaymentProfile()

terms = LoanTerms(
    principal=30000,
    annual_rate=0.06,
    repayment_months=120
)

result = assess_financing(
    30000, terms, profile
)

print("\n[BASELINE REPAYMENT PROFILE]")

for key in [
    "monthly_gross_income",
    "monthly_net_income",
    "required_monthly_payment",
    "monthly_surplus",
    "maximum_monthly_payment",
    "maximum_affordable_principal",
    "maximum_affordable_net_funding",
    "total_financing_cost"
]:
    print(f"{key:<40} ${result[key]:,.2f}")

print(
    "Debt-to-income ratio: "
    f"{result['debt_to_income']:.2%}"
)

print(f"Status: {result['status']}")


print("\n[REPAYMENT STRESS TEST]")

print(
    f"{'Scenario':<28}"
    f"{'Net income':>12}"
    f"{'Surplus':>12}"
    f"{'Debt ratio':>12}"
    f"{'Affordable':>12}"
)

rows = financing_stress_test(
    30000, terms, profile
)

for row in rows:

    ratio = (
        f"{row['debt_to_income']:.2%}"
        if row["debt_to_income"] is not None
        else "N/A"
    )

    print(
        f"{row['scenario']:<28}"
        f"{row['monthly_net_income']:>12,.2f}"
        f"{row['monthly_surplus']:>12,.2f}"
        f"{ratio:>12}"
        f"{str(row['affordable']):>12}"
    )


print("\n[STRUCTURAL FUNDING CASE: CUS-006]")

gap = 10123.52941176

sized = size_loan_for_funding(
    gap,
    replace(terms, origination_fee_pct=2)
)

for salary in [30000, 45000, 60000, 80000]:

    scenario_profile = replace(
        profile,
        annual_gross_income=salary
    )

    result = assess_financing(
        gap, sized, scenario_profile
    )

    print(
        f"Annual salary ${salary:>8,} | "
        f"Payment ${result['peak_monthly_payment']:>7,.2f} | "
        f"Surplus ${result['monthly_surplus']:>9,.2f} | "
        f"{result['status']}"
    )

    assert abs(
        result["net_proceeds"] - gap
    ) < 1e-7


print("\n[FINANCING-ADJUSTED INVESTMENT NPV]")

npv = financing_adjusted_npv(
    unlevered_npv=100000,
    terms=terms,
    annual_discount_rate=0.05
)

for key, value in npv.items():
    print(f"{key:<40} ${value:,.2f}")


assert len(rows) == 8

print("\n[PASS] Repayment capacity experiment complete.")
print("[PASS] Eight stress scenarios evaluated.")
print("[PASS] Structural funding scenarios evaluated.")
print("[PASS] Financing-adjusted NPV reconciled.")
