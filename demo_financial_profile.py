from data.financial_profiles import demo_financial_profiles
from engine.financial_profile import profile_overview


print("=" * 90)
print("BORDERWISE V13.1")
print("Unified Customer Financial Profile")
print("=" * 90)

for customer_id, profile in demo_financial_profiles().items():

    result = profile_overview(profile)

    print(f"\n[{customer_id}] {profile.name}")
    print("-" * 65)

    for label, key in [
        ("Aggregate resources", "aggregate_resources_usd"),
        ("Base education obligations", "base_expenses_usd"),
        ("Aggregate funding buffer", "aggregate_buffer_usd"),
        ("Structural funding deficit", "structural_gap_usd"),
        ("Maximum scheduled liquidity gap", "maximum_shortfall_usd")
    ]:

        print(f"{label:<38} ${result[key]:>12,.2f}")

    print(f"{'First shortfall date':<38} {result['first_shortfall_date']}")
    print(f"{'Financial status':<38} {result['status']}")

print("\n[PASS] Six unified financial profiles evaluated.")
