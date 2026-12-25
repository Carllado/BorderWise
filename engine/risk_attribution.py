"""BorderWise V8.2 controlled risk factor attribution."""

from dataclasses import replace
from datetime import date, timedelta

import numpy as np

from engine.cashflow import project_cashflow
from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)
from engine.advanced_risk import analyze_simulation


RISK_FACTORS = (
    "fx",
    "emergency",
    "delay"
)


def replay_scenarios(
    initial_home,
    initial_usd,
    events,
    config,
    scenarios,
    disabled_factors=()
):
    """Replay original draws under controlled assumptions."""

    disabled = frozenset(disabled_factors)

    if not disabled.issubset(RISK_FACTORS):
        raise ValueError("Unknown risk factor.")

    ordered = sorted(
        events,
        key=lambda event: date.fromisoformat(event.date)
    )

    emergency_index = next(
        (
            i for i, event in enumerate(ordered)
            if event.kind == "expense"
            and event.name.lower() == "emergency expense"
        ),
        None
    )

    transfer_index = next(
        (
            i for i, event in enumerate(ordered)
            if event.kind == "transfer"
        ),
        None
    )

    rows = []

    for original in scenarios:
        modified = list(ordered)

        shock = (
            config.fx_mean_pct
            if "fx" in disabled
            else original["fx_shock_pct"]
        )

        emergency = (
            0.0
            if "emergency" in disabled
            else original["emergency_cost"]
        )

        delay = (
            0
            if "delay" in disabled
            else original["transfer_delay_days"]
        )

        if emergency_index is not None:
            modified[emergency_index] = replace(
                modified[emergency_index],
                amount=float(emergency)
            )

        if transfer_index is not None:
            event = modified[transfer_index]

            modified[transfer_index] = replace(
                event,
                date=(
                    date.fromisoformat(event.date)
                    + timedelta(days=int(delay))
                ).isoformat()
            )

        result = project_cashflow(
            initial_home,
            initial_usd + config.additional_usd,
            modified,
            fx_shock_pct=float(shock)
        )

        rows.append({
            "simulation": original["simulation"],
            "fx_shock_pct": float(shock),
            "emergency_cost": float(emergency),
            "transfer_delay_days": int(delay),
            "maximum_shortfall":
                result["maximum_shortfall"],
            "failed_transfers":
                result["failed_transfers"],
            "ending_usd": result["ending_usd"],
            "ending_home": result["ending_home"],
            "first_shortfall_date":
                result["first_shortfall_date"],
            "status": result["status"]
        })

    return {"scenarios": rows}


def paired_risk_change(baseline, counterfactual):
    """Count improved and worsened paired outcomes."""

    def risk_flags(rows):
        return np.asarray([
            row["maximum_shortfall"] > 0
            or row["failed_transfers"] > 0
            for row in rows
        ], dtype=bool)

    before = baseline["scenarios"]
    after = counterfactual["scenarios"]

    if not before or len(before) != len(after):
        raise ValueError("Invalid paired scenarios.")

    if any(
        a["simulation"] != b["simulation"]
        for a, b in zip(before, after)
    ):
        raise ValueError("Scenario IDs do not match.")

    a = risk_flags(before)
    b = risk_flags(after)

    return {
        "improved_count": int(np.sum(a & ~b)),
        "worsened_count": int(np.sum(~a & b)),
        "unchanged_count": int(np.sum(a == b))
    }


def analyze_risk_factors(
    initial_home,
    initial_usd,
    events,
    config=None
):
    """Evaluate individual and joint factor removal."""

    if config is None:
        config = SimulationConfig()

    events = tuple(events)

    baseline = simulate_risk(
        initial_home,
        initial_usd,
        events,
        config
    )

    base = analyze_simulation(baseline)

    experiments = [
        ("Baseline", ()),
        ("Currency uncertainty", ("fx",)),
        ("Emergency expenses", ("emergency",)),
        ("Transfer delays", ("delay",)),
        ("All factors neutralized", RISK_FACTORS)
    ]

    rows = []

    for name, disabled in experiments:
        if not disabled:
            counterfactual = baseline
            metrics = base
        else:
            counterfactual = replay_scenarios(
                initial_home,
                initial_usd,
                events,
                config,
                baseline["scenarios"],
                disabled
            )

            metrics = analyze_simulation(
                counterfactual
            )

        paired = paired_risk_change(
            baseline,
            counterfactual
        )

        rows.append({
            "factor": name,
            "disabled_factors": disabled,

            "financial_risk_probability":
                metrics["financial_risk_probability"],

            "shortfall_probability":
                metrics["shortfall_probability"],

            "transfer_failure_probability":
                metrics["transfer_failure_probability"],

            "expected_funding_gap":
                metrics["expected_funding_gap"],

            "var95": metrics["var95"],
            "cvar95": metrics["cvar95"],

            "risk_reduction_pp": 100 * (
                base["financial_risk_probability"]
                - metrics["financial_risk_probability"]
            ),

            "expected_gap_reduction": (
                base["expected_funding_gap"]
                - metrics["expected_funding_gap"]
            ),

            "cvar95_reduction": (
                base["cvar95"]
                - metrics["cvar95"]
            ),

            **paired
        })

    ranked = sorted(
        rows[1:4],
        key=lambda row: row["risk_reduction_pp"],
        reverse=True
    )

    return {
        "simulations": config.simulations,
        "seed": config.seed,
        "baseline": rows[0],
        "experiments": rows,
        "ranked_factors": ranked,
        "dominant_factor": (
            ranked[0]["factor"]
            if ranked[0]["risk_reduction_pp"] > 0
            else None
        ),
        "residual_risk_probability":
            rows[-1]["financial_risk_probability"]
    }
