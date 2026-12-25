"""BorderWise V12.1 education loan research."""

from dataclasses import replace

from engine.loan_math import (
    LoanTerms,
    analyze_loan,
    principal_for_net_funding
)


base = LoanTerms(
    principal=30000,
    annual_rate=0.06,
    repayment_months=120
)

experiments = [
    ("Baseline", base),

    ("Lower interest rate", replace(
        base, annual_rate=0.04
    )),

    ("Higher interest rate", replace(
        base, annual_rate=0.08
    )),

    ("Extended repayment", replace(
        base, repayment_months=240
    )),

    ("Capitalized grace period", replace(
        base, grace_months=24
    )),

    ("Interest-only grace period", replace(
        base,
        grace_months=24,
        grace_mode="interest_only"
    )),

    ("Additional $100 monthly", replace(
        base, extra_monthly_payment=100
    )),

    ("2% origination fee", replace(
        base, origination_fee_pct=2
    ))
]


print("=" * 90)
print("BORDERWISE V12.1")
print("Education Loan Mathematics Laboratory")
print("=" * 90)

print(
    f"{'Financing scenario':<32}"
    f"{'Payment':>12}"
    f"{'Interest':>15}"
    f"{'Total cost':>15}"
    f"{'Months':>10}"
)

print("-" * 90)

for name, terms in experiments:

    result = analyze_loan(terms)

    print(
        f"{name:<32}"
        f"{result['target_monthly_payment']:>12,.2f}"
        f"{result['total_interest']:>15,.2f}"
        f"{result['total_financing_cost']:>15,.2f}"
        f"{result['total_duration_months']:>10}"
    )

    for key in [
        "principal_accounting_error",
        "payment_accounting_error",
        "financing_accounting_error"
    ]:
        assert abs(result[key]) < 1e-7

    assert result["ending_balance"] < 1e-7


print("\n[STRUCTURAL FUNDING CASE]")

gap = 10123.52941176

principal = principal_for_net_funding(
    gap,
    origination_fee_pct=2
)

result = analyze_loan(
    LoanTerms(
        principal=principal,
        annual_rate=0.06,
        repayment_months=120,
        origination_fee_pct=2
    )
)

print(f"Illustrative funding gap: ${gap:,.2f}")
print(f"Required gross principal: ${principal:,.2f}")

print(
    "Net accessible funding: "
    f"${result['net_proceeds']:,.2f}"
)

print(
    "Monthly repayment: "
    f"${result['required_monthly_payment']:,.2f}"
)

print(
    "Total financing cost: "
    f"${result['total_financing_cost']:,.2f}"
)

print(
    "Total repayment: "
    f"${result['total_repayment']:,.2f}"
)

assert abs(result["net_proceeds"] - gap) < 1e-7

print("\n[PASS] All eight financing scenarios reconciled.")
print("[PASS] Structural funding illustration reconciled.")
print("[PASS] Loan mathematics experiment complete.")
