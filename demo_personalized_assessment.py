from time import perf_counter

from data.financial_profiles import demo_financial_profiles
from engine.personalized_assessment import assess_customer


started = perf_counter()

print("=" * 80)
print("BORDERWISE V13.2")
print("Personalized Financial Intelligence")
print("=" * 80)

for customer_id, profile in demo_financial_profiles().items():

    result = assess_customer(
        profile,
        simulations=1000,
        seed=42
    )

    overview = result["overview"]
    risk = result["risk"]
    capital = result["capital"]

    print(f"\n[{customer_id}] {profile.name}")
    print("-" * 65)

    print(
        "Aggregate resources: "
        f"${overview['aggregate_resources_usd']:,.2f}"
    )

    print(
        "Structural deficit: "
        f"${overview['structural_gap_usd']:,.2f}"
    )

    print(
        "Scheduled liquidity gap: "
        f"${overview['maximum_shortfall_usd']:,.2f}"
    )

    print(
        "Modeled financial risk: "
        f"{risk['financial_risk_probability']:.2%}"
    )

    print("Risk classification:", result["risk_class"])

    print(
        "95% funding-gap VaR: "
        f"${risk['var95']:,.2f}"
    )

    print(
        "95% funding-gap CVaR: "
        f"${risk['cvar95']:,.2f}"
    )

    print(
        "Dominant risk factor:",
        result["attribution"]["dominant_factor"]
    )

    print("Capital candidates:", capital["candidate_count"])
    print("Qualifying candidates:", capital["qualifying_count"])
    print("Targets achievable:", capital["target_achievable"])

    strategy = capital["lowest_risk_strategy"]

    if strategy is not None:
        print(
            "Lowest evaluated risk: "
            f"{strategy['financial_risk_probability']:.2%}"
        )
        print(
            "Reserve breach probability: "
            f"{strategy['reserve_breach_probability']:.2%}"
        )

    print("\nFinancial action plan:")

    for index, action in enumerate(result["action_plan"], 1):

        print(
            f"  {index}. [{action['priority']}] "
            f"{action['title']}"
        )

print("\n" + "=" * 80)
print("[PASS] Six personalized assessments completed.")
print(f"Execution time: {perf_counter() - started:.3f}s")
