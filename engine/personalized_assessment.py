"""BorderWise V13.2 personalized financial intelligence."""

from dataclasses import replace
from datetime import date

from engine.financial_profile import (
    CustomerProfile,
    profile_overview
)
from engine.monte_carlo import simulate_risk
from engine.advanced_risk import analyze_simulation
from engine.risk_attribution import analyze_risk_factors
from engine.cashflow import cashflow_stress_test

from engine.capital_allocation import (
    CapitalConstraints,
    maximum_affordable_conversion
)

from engine.capital_optimization import (
    generate_allocations,
    optimize_capital
)


def classify_assessment_risk(probability):

    if probability < 0.05:
        return "LOW"

    if probability < 0.20:
        return "MODERATE"

    if probability < 0.50:
        return "HIGH"

    return "CRITICAL"


def permitted_advance_days(profile):

    transfers = [
        date.fromisoformat(event.date)
        for event in profile.events
        if event.kind == "transfer"
    ]

    if not transfers:
        return 0

    available = (
        min(transfers)
        - date.fromisoformat(profile.start_date)
    ).days

    return max(0, min(14, available))


def assessment_allocations(profile):

    maximum_conversion = min(
        10000.0,
        maximum_affordable_conversion(
            profile.initial_home,
            profile.exchange_rate,
            profile.minimum_home_reserve,
            profile.markup_pct,
            profile.fixed_fee
        )
    )

    conversions = sorted({
        0.0,
        min(2500.0, maximum_conversion),
        min(5000.0, maximum_conversion)
    })

    external = sorted({
        0.0,
        min(2500.0, profile.maximum_external_usd),
        min(5000.0, profile.maximum_external_usd),
        profile.maximum_external_usd
    })

    advance = permitted_advance_days(profile)

    timing = sorted({
        0,
        min(7, advance),
        advance
    })

    return generate_allocations(
        conversions=conversions,
        external_funding=external,
        advance_days=timing
    )


def build_action_plan(overview, risk, attribution, capital):

    actions = []

    if overview["structural_gap_usd"] > 0:

        actions.append({
            "priority": "CRITICAL",
            "category": "Funding sufficiency",
            "title": "Address aggregate funding deficit",
            "amount_usd": overview["structural_gap_usd"],
            "description": (
                "Even before transfer fees and timing "
                "constraints, modeled resources are "
                "insufficient for base obligations. "
                "Review scholarships, education costs "
                "and potential financing."
            )
        })

    if overview["maximum_shortfall_usd"] > 0:

        actions.append({
            "priority": "HIGH",
            "category": "Liquidity",
            "title": "Review payment deadline funding",
            "amount_usd": overview["maximum_shortfall_usd"],
            "date": overview["first_shortfall_date"],
            "description": (
                "The scheduled cash flow contains a "
                "projected funding gap. Review the "
                "availability and timing of USD funds."
            )
        })

    if overview["failed_transfers"] > 0:

        actions.append({
            "priority": "HIGH",
            "category": "Transfers",
            "title": "Review unaffordable scheduled transfers",
            "description": (
                "One or more scheduled transfers exceed "
                "available home-currency funds."
            )
        })

    if risk["financial_risk_probability"] >= 0.05:

        actions.append({
            "priority": "HIGH",
            "category": "Risk management",
            "title": "Review modeled financial uncertainty",
            "description": (
                "Dominant modeled risk factor: "
                + str(attribution["dominant_factor"])
            )
        })

    if capital["target_achievable"]:

        strategy = capital["minimum_funding_strategy"]

        actions.append({
            "priority": "MEDIUM",
            "category": "Capital strategy",
            "title": "Evaluate a target-compliant alternative",
            "converted_usd": strategy["converted_usd"],
            "external_usd": strategy["external_usd"],
            "advance_days": strategy["advance_days"],
            "description": (
                "This candidate satisfies both modeled "
                "risk thresholds in the evaluated scenarios. "
                "It is not a guarantee of future outcomes."
            )
        })

    else:

        actions.append({
            "priority": "HIGH",
            "category": "Capital strategy",
            "title": "No target-compliant strategy found",
            "description": (
                "The evaluated candidate grid does not "
                "satisfy both risk and reserve constraints. "
                "Review funding, payment schedules and "
                "household reserve requirements."
            )
        })

    return actions


def assess_customer(
    profile,
    simulations=1000,
    seed=42,
    risk_target=0.05,
    reserve_breach_limit=0.05
):

    if not isinstance(profile, CustomerProfile):
        raise ValueError("A CustomerProfile is required.")

    config = replace(
        profile.risk_config,
        simulations=simulations,
        seed=seed
    )

    inputs = profile.engine_inputs()

    overview = profile_overview(profile)

    simulation = simulate_risk(
        **inputs,
        config=config
    )

    risk = analyze_simulation(simulation)

    attribution = analyze_risk_factors(
        profile.initial_home,
        profile.initial_usd,
        profile.normalized_events(),
        config
    )

    fx_stress = cashflow_stress_test(
        **inputs,
        shocks=(
            [0]
            if profile.currency == "USD"
            else [-10, 0, 5, 10, 20]
        )
    )

    constraints = CapitalConstraints(
        minimum_home_reserve=profile.minimum_home_reserve,
        maximum_external_usd=profile.maximum_external_usd,
        maximum_converted_usd=10000,
        maximum_advance_days=permitted_advance_days(profile)
    )

    capital = optimize_capital(
        **inputs,
        exchange_rate=profile.exchange_rate,
        constraints=constraints,
        config=config,
        allocations=assessment_allocations(profile),
        markup_pct=profile.markup_pct,
        fixed_fee=profile.fixed_fee,
        risk_target=risk_target,
        reserve_breach_limit=reserve_breach_limit
    )

    actions = build_action_plan(
        overview,
        risk,
        attribution,
        capital
    )

    return {
        "assessment_version": "13.2",
        "profile_name": profile.name,
        "institution": profile.institution,
        "currency": profile.currency,
        "start_date": profile.start_date,
        "end_date": profile.end_date,

        "simulations": simulations,
        "seed": seed,

        "risk_class": classify_assessment_risk(
            risk["financial_risk_probability"]
        ),

        "overview": overview,
        "risk": risk,
        "attribution": attribution,
        "fx_stress": fx_stress,
        "capital": capital,

        "financing_requirement": {
            "minimum_structural_gap_usd": (
                overview["structural_gap_usd"]
            ),
            "repayment_affordability_assessed": False,
            "loan_proceeds_included": False
        },

        "action_plan": actions,

        "limitations": [
            "Probabilities depend on illustrative assumptions.",
            "Aggregate resources exclude transfer costs.",
            "Simulated transfer delays may extend beyond the planning period.",
            "Capital strategies are evaluated on a finite candidate grid.",
            "Strategy selection and risk evaluation use the same simulation seed.",
            "Structural funding gaps are not complete borrowing requirements.",
            "Loan eligibility and repayment affordability require separate assessment."
        ]
    }
