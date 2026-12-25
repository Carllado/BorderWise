from data.demo_profiles import taiwan_student

from engine.cashflow import (
    project_cashflow,
    cashflow_stress_test
)

p = taiwan_student()

r = project_cashflow(
    p["initial_home"],
    p["initial_usd"],
    p["events"]
)

print("=" * 95)
print("BORDERWISE V2.0 | DEADLINE-AWARE CASH FLOW")
print("BW-DEMO-002 | Taiwan -> United States")
print("=" * 95)

print(
    f"{'Date':12} {'Event':28} "
    f"{'USD Balance':>14} {'TWD Balance':>16} "
    f"{'Gap':>12}"
)

for row in r["timeline"]:
    print(
        f"{row['date']:12} "
        f"{row['name']:28} "
        f"{row['usd_balance']:14,.2f} "
        f"{row['home_balance']:16,.2f} "
        f"{row['shortfall']:12,.2f}"
    )

print("=" * 95)
print("FINANCIAL RISK SUMMARY")
print("=" * 95)

print(f"Ending USD:          ${r['ending_usd']:,.2f}")
print(f"Ending TWD:          NT${r['ending_home']:,.2f}")
print(f"Minimum USD:         ${r['minimum_usd']:,.2f}")
print(f"Maximum shortfall:   ${r['maximum_shortfall']:,.2f}")
print(f"First shortfall:     {r['first_shortfall_date']}")
print(f"Shortfall events:    {r['shortfall_events']}")
print(f"Failed transfers:    {r['failed_transfers']}")
print(f"Total transfer fees: NT${r['total_transfer_fees']:,.2f}")
print(f"Status:              {r['status']}")

print("=" * 95)
print("FX STRESS TEST")
print("=" * 95)

print(
    f"{'Shock':>7} {'Ending TWD':>16} "
    f"{'Ending USD':>14} {'Maximum Gap':>14} "
    f"{'Failed TX':>10}"
)

for row in cashflow_stress_test(
    p["initial_home"],
    p["initial_usd"],
    p["events"]
):
    print(
        f"{row['shock_pct']:+6.0f}% "
        f"{row['ending_home']:16,.2f} "
        f"{row['ending_usd']:14,.2f} "
        f"{row['maximum_shortfall']:14,.2f} "
        f"{row['failed_transfers']:10}"
    )

print("=" * 95)
print("Illustrative financial scenario.")
print("Not a live banking or exchange-rate service.")
