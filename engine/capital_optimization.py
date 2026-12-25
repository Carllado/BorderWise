"""BorderWise V11.2 constrained capital optimization."""

from dataclasses import replace
from datetime import date, timedelta
from itertools import product
from math import isfinite, fsum

from engine.capital_allocation import (
    CapitalAllocation,
    CapitalConstraints,
    allocate_capital
)

from engine.cashflow import project_cashflow
from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)

from engine.decision import Strategy, apply_strategy
from engine.advanced_risk import analyze_simulation


def validate_probability(value):
    if not isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Probability must be between 0 and 1.")


def generate_allocations(
    conversions=(0, 1000, 2500, 5000, 7500, 10000),
    external_funding=(0, 1000, 2500, 5000),
    advance_days=(0, 3, 7, 14)
):
    """Generate a discrete grid of capital allocations."""

    conversions = sorted(set(conversions))
    external_funding = sorted(set(external_funding))
    advance_days = sorted(set(advance_days))

    if not conversions or not external_funding or not advance_days:
        raise ValueError("Candidate grids cannot be empty.")

    return [
        CapitalAllocation(
            name=f"Convert {c:g} | External {e:g} | Advance {d}d",
            converted_usd=c,
            external_usd=e,
            advance_days=d
        )
        for c, e, d in product(
            conversions, external_funding, advance_days
        )
    ]


def evaluate_reserve_exposure(
    initial_home,
    initial_usd,
    events,
    simulation,
    minimum_home_reserve
):
    """Replay scenarios to measure reserve exposure over time."""

    events = sorted(events, key=lambda e: e.date)

    transfer_index = next(
        (
            i for i, e in enumerate(events)
            if e.kind == "transfer"
        ),
        None
    )

    emergency_index = next(
        (
            i for i, e in enumerate(events)
            if e.kind == "expense"
            and e.name.lower() == "emergency expense"
        ),
        None
    )

    breaches = 0
    minimum_balances = []
    total_fees = []

    for scenario in simulation["scenarios"]:

        modified = list(events)

        if emergency_index is not None:
            modified[emergency_index] = replace(
                modified[emergency_index],
                amount=scenario["emergency_cost"]
            )

        if transfer_index is not None:
            event = modified[transfer_index]

            delayed_date = (
                date.fromisoformat(event.date)
                + timedelta(
                    days=int(scenario["transfer_delay_days"])
                )
            )

            modified[transfer_index] = replace(
                event,
                date=delayed_date.isoformat()
            )

        projection = project_cashflow(
            initial_home,
            initial_usd,
            modified,
            fx_shock_pct=scenario["fx_shock_pct"]
        )

        minimum_balance = min(
            [initial_home] + [
                row["home_balance"]
                for row in projection["timeline"]
            ]
        )

        minimum_balances.append(minimum_balance)

        total_fees.append(
            projection["total_transfer_fees"]
        )

        if minimum_balance < minimum_home_reserve - 1e-8:
            breaches += 1

    n = len(minimum_balances)

    return {
        "reserve_breach_probability": breaches / n,
        "worst_home_balance": min(minimum_balances),
        "mean_minimum_home_balance": (
            fsum(minimum_balances) / n
        ),
        "mean_future_transfer_fees_home": (
            fsum(total_fees) / n
        )
    }


def evaluate_allocation(
    initial_home,
    initial_usd,
    events,
    exchange_rate,
    allocation,
    constraints=None,
    config=None,
    markup_pct=0.0,
    fixed_fee=0.0,
    risk_target=0.05,
    reserve_breach_limit=0.05
):
    """Evaluate one allocation under financial uncertainty."""

    constraints = constraints or CapitalConstraints()
    config = config or SimulationConfig()

    validate_probability(risk_target)
    validate_probability(reserve_breach_limit)

    events = tuple(events)

    # Existing additional_usd is external funding.
    # Include it in accounting and external funding limits.
    effective_allocation = replace(
        allocation,
        external_usd=(
            allocation.external_usd + config.additional_usd
        )
    )

    accounting = allocate_capital(
        initial_home,
        initial_usd,
        exchange_rate,
        effective_allocation,
        constraints,
        markup_pct,
        fixed_fee
    )

    result = {
        **accounting,
        "candidate_external_usd": allocation.external_usd,
        "preexisting_external_usd": config.additional_usd,
        "risk_target": risk_target,
        "reserve_breach_limit": reserve_breach_limit,
        "simulated": False,
        "meets_targets": False
    }

    if not accounting["feasible"]:
        return result

    if allocation.advance_days and not any(
        e.kind == "transfer" for e in events
    ):
        result["feasible"] = False
        result["violations"].append(
            "No transfer available for advancement"
        )
        return result

    modified_events = apply_strategy(
        events,
        Strategy(
            name=allocation.name,
            advance_days=allocation.advance_days,
            additional_usd=0
        )
    )

    # External funding has already been credited.
    # Prevent double counting inside Monte Carlo.
    simulation_config = replace(
        config,
        additional_usd=0
    )

    simulation = simulate_risk(
        accounting["home_after"],
        accounting["usd_after"],
        modified_events,
        simulation_config
    )

    risk = analyze_simulation(simulation)

    reserve = evaluate_reserve_exposure(
        accounting["home_after"],
        accounting["usd_after"],
        modified_events,
        simulation,
        constraints.minimum_home_reserve
    )

    total_fees_home = (
        accounting["conversion_fees_home"]
        + reserve["mean_future_transfer_fees_home"]
    )

    result.update({
        "simulated": True,
        "simulations": config.simulations,
        "seed": config.seed,

        "financial_risk_probability":
            risk["financial_risk_probability"],

        "shortfall_probability":
            risk["shortfall_probability"],

        "transfer_failure_probability":
            risk["transfer_failure_probability"],

        "expected_funding_gap":
            risk["expected_funding_gap"],

        "var95": risk["var95"],
        "cvar95": risk["cvar95"],

        "mean_ending_home":
            simulation["mean_ending_home"],

        "mean_ending_usd":
            simulation["mean_ending_usd"],

        "mean_total_fees_home": total_fees_home,

        "mean_total_fees_usd":
            total_fees_home / exchange_rate,

        **reserve
    })

    result["meets_targets"] = (
        result["financial_risk_probability"] <= risk_target
        and result["reserve_breach_probability"]
        <= reserve_breach_limit
    )

    return result


OBJECTIVES = (
    "financial_risk_probability",
    "reserve_breach_probability",
    "cvar95",
    "external_usd",
    "converted_usd",
    "advance_days",
    "mean_total_fees_usd"
)


def dominates(a, b, tolerance=1e-9):
    """True if a is no worse on all objectives and better on one."""

    return (
        all(
            a[k] <= b[k] + tolerance
            for k in OBJECTIVES
        )
        and any(
            a[k] < b[k] - tolerance
            for k in OBJECTIVES
        )
    )


def capital_pareto_frontier(results):
    feasible = [
        r for r in results
        if r["feasible"] and r["simulated"]
    ]

    return [
        candidate
        for i, candidate in enumerate(feasible)
        if not any(
            dominates(other, candidate)
            for j, other in enumerate(feasible)
            if i != j
        )
    ]


def optimize_capital(
    initial_home,
    initial_usd,
    events,
    exchange_rate,
    constraints=None,
    config=None,
    allocations=None,
    markup_pct=0.0,
    fixed_fee=0.0,
    risk_target=0.05,
    reserve_breach_limit=0.05
):
    """Evaluate feasible strategies and identify efficient alternatives."""

    constraints = constraints or CapitalConstraints()
    config = config or SimulationConfig(simulations=1000)

    validate_probability(risk_target)
    validate_probability(reserve_breach_limit)

    events = tuple(events)

    allocations = list(
        generate_allocations()
        if allocations is None
        else allocations
    )

    if not allocations:
        raise ValueError("At least one allocation is required.")

    # Always retain a reference baseline.
    if not any(
        a.converted_usd == 0
        and a.external_usd == 0
        and a.advance_days == 0
        for a in allocations
    ):
        allocations.insert(0, CapitalAllocation())

    results = [
        evaluate_allocation(
            initial_home,
            initial_usd,
            events,
            exchange_rate,
            allocation,
            constraints,
            config,
            markup_pct,
            fixed_fee,
            risk_target,
            reserve_breach_limit
        )
        for allocation in allocations
    ]

    feasible = [
        r for r in results
        if r["feasible"] and r["simulated"]
    ]

    baseline = next(
        r for r in results
        if r["converted_usd"] == 0
        and r["candidate_external_usd"] == 0
        and r["advance_days"] == 0
    )

    for r in feasible:
        r["risk_reduction_pp"] = (
            100 * (
                baseline["financial_risk_probability"]
                - r["financial_risk_probability"]
            )
            if baseline["simulated"]
            else None
        )

    qualifying = [
        r for r in feasible
        if r["meets_targets"]
    ]

    # Lowest risk is a diagnostic, not necessarily
    # the most affordable strategy.
    lowest_risk = min(
        feasible,
        key=lambda r: (
            r["financial_risk_probability"],
            r["reserve_breach_probability"],
            r["cvar95"],
            r["external_usd"],
            r["converted_usd"],
            r["advance_days"]
        ),
        default=None
    )

    # Among target-compliant candidates, prioritize
    # minimum external funding.
    minimum_funding = min(
        qualifying,
        key=lambda r: (
            r["external_usd"],
            r["mean_total_fees_usd"],
            r["converted_usd"],
            r["advance_days"],
            r["financial_risk_probability"],
            r["cvar95"]
        ),
        default=None
    )

    return {
        "candidate_count": len(results),
        "feasible_count": len(feasible),
        "infeasible_count": len(results) - len(feasible),
        "qualifying_count": len(qualifying),
        "simulations_per_candidate": config.simulations,
        "reported_trajectories": (
            len(feasible) * config.simulations
        ),
        "seed": config.seed,
        "risk_target": risk_target,
        "reserve_breach_limit": reserve_breach_limit,
        "baseline": baseline,
        "lowest_risk_strategy": lowest_risk,
        "minimum_funding_strategy": minimum_funding,
        "minimum_external_usd": (
            minimum_funding["external_usd"]
            if minimum_funding is not None
            else None
        ),
        "target_achievable": bool(qualifying),
        "pareto_frontier": capital_pareto_frontier(results),
        "results": results
    }
