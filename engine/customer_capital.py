"""BorderWise V11.3 customer capital optimization research."""

from dataclasses import replace
from math import fsum, isfinite

from data.customer_profiles import customer_portfolio

from engine.capital_allocation import (
    CapitalConstraints,
    structural_funding_assessment
)

from engine.capital_optimization import (
    generate_allocations,
    optimize_capital
)


def evaluate_customer_capital(
    customer,
    simulations=10000,
    seed=42,
    reserve_usd=3125,
    maximum_external_usd=5000,
    risk_target=0.05,
    reserve_breach_limit=0.05,
    allocations=None
):
    """Evaluate capital strategies for one synthetic household."""

    if not isfinite(reserve_usd) or reserve_usd < 0:
        raise ValueError("Invalid reserve requirement.")

    transfers = sorted(
        [
            e for e in customer["events"]
            if e.kind == "transfer"
        ],
        key=lambda e: e.date
    )

    if not transfers:
        raise ValueError("Customer requires a reference transfer.")

    reference = transfers[0]
    rate = reference.exchange_rate

    config = replace(
        customer["config"],
        simulations=simulations,
        seed=seed
    )

    constraints = CapitalConstraints(
        minimum_home_reserve=reserve_usd * rate,
        maximum_external_usd=maximum_external_usd,
        maximum_converted_usd=10000,
        maximum_advance_days=14
    )

    structural = structural_funding_assessment(
        customer["initial_home"],
        customer["initial_usd"],
        customer["events"],
        fx_mean_pct=config.fx_mean_pct,
        additional_usd=config.additional_usd
    )

    optimization = optimize_capital(
        customer["initial_home"],
        customer["initial_usd"],
        customer["events"],
        rate,
        constraints=constraints,
        config=config,
        allocations=allocations,
        markup_pct=reference.markup_pct,
        fixed_fee=reference.fixed_fee,
        risk_target=risk_target,
        reserve_breach_limit=reserve_breach_limit
    )

    baseline = optimization["baseline"]
    lowest = optimization["lowest_risk_strategy"]
    qualifying = optimization["minimum_funding_strategy"]

    feasible = [
        r for r in optimization["results"]
        if r["simulated"]
    ]

    internal_only = [
        r for r in feasible
        if r["external_usd"] == 0
    ]

    internal_best = min(
        internal_only,
        key=lambda r: (
            r["financial_risk_probability"],
            r["reserve_breach_probability"],
            r["cvar95"],
            r["converted_usd"],
            r["advance_days"]
        ),
        default=None
    )

    if structural["structural_deficit"]:
        diagnosis = "Structural funding deficit"

    elif qualifying is not None:
        if qualifying["external_usd"] == 0:
            diagnosis = "Targets achievable without external funding"
        else:
            diagnosis = "Targets achievable with external funding"

    elif lowest is None:
        diagnosis = "No immediately feasible allocation"

    elif any(
        r["financial_risk_probability"] <= risk_target
        for r in feasible
    ):
        diagnosis = "Reserve constraint or competing risk targets"

    else:
        diagnosis = "Risk target not achieved within candidate grid"

    return {
        "customer_id": customer["customer_id"],
        "name": customer["name"],
        "currency": customer["currency"],
        "reference_rate": rate,
        "minimum_home_reserve": reserve_usd * rate,
        "reserve_usd": reserve_usd,

        "diagnosis": diagnosis,
        "structural_assessment": structural,

        "baseline_risk": baseline.get(
            "financial_risk_probability"
        ),

        "baseline_reserve_risk": baseline.get(
            "reserve_breach_probability"
        ),

        "lowest_risk": (
            lowest["financial_risk_probability"]
            if lowest is not None else None
        ),

        "lowest_risk_reserve_probability": (
            lowest["reserve_breach_probability"]
            if lowest is not None else None
        ),

        "best_internal_only_risk": (
            internal_best["financial_risk_probability"]
            if internal_best is not None else None
        ),

        "minimum_external_usd":
            optimization["minimum_external_usd"],

        "target_achievable":
            optimization["target_achievable"],

        "zero_external_target_achievable": any(
            r["meets_targets"] for r in internal_only
        ),

        "candidate_count":
            optimization["candidate_count"],

        "feasible_count":
            optimization["feasible_count"],

        "qualifying_count":
            optimization["qualifying_count"],

        "reported_trajectories":
            optimization["reported_trajectories"],

        "pareto_count":
            len(optimization["pareto_frontier"]),

        "baseline": baseline,
        "lowest_risk_strategy": lowest,
        "best_internal_only_strategy": internal_best,
        "minimum_funding_strategy": qualifying,
        "optimization": optimization
    }


def evaluate_capital_portfolio(
    customers=None,
    simulations=10000,
    seed=42,
    reserve_usd=3125,
    maximum_external_usd=5000,
    risk_target=0.05,
    reserve_breach_limit=0.05,
    allocations=None
):
    """Evaluate a portfolio of synthetic customer profiles."""

    customers = list(
        customer_portfolio()
        if customers is None else customers
    )

    if not customers:
        raise ValueError("Customer portfolio cannot be empty.")

    ids = [c["customer_id"] for c in customers]

    if len(set(ids)) != len(ids):
        raise ValueError("Customer IDs must be unique.")

    allocations = list(
        generate_allocations()
        if allocations is None else allocations
    )

    rows = []

    for index, customer in enumerate(customers, 1):

        print(
            f"[{index}/{len(customers)}] "
            f"Evaluating {customer['customer_id']} "
            f"- {customer['name']}...",
            flush=True
        )

        row = evaluate_customer_capital(
            customer,
            simulations=simulations,
            seed=seed,
            reserve_usd=reserve_usd,
            maximum_external_usd=maximum_external_usd,
            risk_target=risk_target,
            reserve_breach_limit=reserve_breach_limit,
            allocations=allocations
        )

        rows.append(row)

        print(
            f"[COMPLETE] {customer['customer_id']} | "
            f"{row['reported_trajectories']:,} trajectories",
            flush=True
        )

    comparable = [
        r for r in rows
        if r["baseline_risk"] is not None
        and r["lowest_risk"] is not None
    ]

    n = len(comparable)

    return {
        "customer_count": len(rows),
        "comparable_customer_count": n,
        "simulations_per_candidate": simulations,
        "seed": seed,
        "risk_target": risk_target,
        "reserve_breach_limit": reserve_breach_limit,
        "reserve_usd": reserve_usd,
        "maximum_external_usd": maximum_external_usd,

        "candidate_count": sum(
            r["candidate_count"] for r in rows
        ),

        "feasible_count": sum(
            r["feasible_count"] for r in rows
        ),

        "qualifying_count": sum(
            r["qualifying_count"] for r in rows
        ),

        "reported_trajectories": sum(
            r["reported_trajectories"] for r in rows
        ),

        "customers_meeting_targets": sum(
            r["target_achievable"] for r in rows
        ),

        "customers_meeting_targets_without_external": sum(
            r["zero_external_target_achievable"]
            for r in rows
        ),

        "structurally_underfunded_customers": sum(
            r["structural_assessment"]["structural_deficit"]
            for r in rows
        ),

        "equal_weight_baseline_risk": (
            fsum(r["baseline_risk"] for r in comparable) / n
            if n else None
        ),

        "equal_weight_lowest_risk": (
            fsum(r["lowest_risk"] for r in comparable) / n
            if n else None
        ),

        "customers": rows
    }
