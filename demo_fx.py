from engine.fx import (
    transfer_cost,
    break_even_rate,
    funding_resilience,
    sensitivity_analysis
)

USD_AMOUNT = 81000
HOME_FUNDS = 2700000
FX_RATE = 32.0
MARKUP = 0.5
FIXED_FEE = 500

result = transfer_cost(
    USD_AMOUNT, FX_RATE, MARKUP, FIXED_FEE
)

resilience = funding_resilience(
    HOME_FUNDS, result.total_cost
)

threshold = break_even_rate(
    HOME_FUNDS, USD_AMOUNT, MARKUP, FIXED_FEE
)

print("=" * 76)
print("BORDERWISE | FINANCIAL INTELLIGENCE ENGINE V1.0")
print("BW-DEMO-001 | Taiwan -> United States")
print("=" * 76)

print(f"USD obligations:     ${USD_AMOUNT:,.2f}")
print(f"Available funding:   NT${HOME_FUNDS:,.2f}")
print(f"Exchange rate:       {FX_RATE:.4f} TWD/USD")
print(f"Provider markup:     {MARKUP:.2f}%")
print(f"Fixed fee:           NT${FIXED_FEE:,.2f}")

print("-" * 76)

print(f"Base conversion:     NT${result.base_cost:,.2f}")
print(f"Total fees:          NT${result.total_fees:,.2f}")
print(f"Total requirement:   NT${result.total_cost:,.2f}")
print(f"Financial buffer:    NT${resilience['buffer']:,.2f}")
print(f"Funding coverage:    {resilience['coverage_pct']:.2f}%")
print(f"Break-even rate:     {threshold:.4f} TWD/USD")
print(f"Funding status:      {resilience['status']}")

print("=" * 76)
print("EXCHANGE RATE SENSITIVITY ANALYSIS")
print("=" * 76)

print(
    f"{'Shock':>7} {'FX Rate':>10} "
    f"{'Cost (TWD)':>16} {'Buffer (TWD)':>17} "
    f"{'Status':>12}"
)

for row in sensitivity_analysis(
    USD_AMOUNT, FX_RATE, HOME_FUNDS, MARKUP, FIXED_FEE
):
    print(
        f"{row['shock_pct']:>+6.0f}% "
        f"{row['exchange_rate']:>10.4f} "
        f"{row['total_cost']:>16,.2f} "
        f"{row['buffer']:>17,.2f} "
        f"{row['status']:>12}"
    )

print("=" * 76)
print("Illustrative scenario. Not live exchange-rate data.")
