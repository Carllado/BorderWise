"""BorderWise V9.2 probabilistic macro stress testing."""

from dataclasses import replace

from engine.macroeconomics import (
    MacroScenario,
    apply_macro_scenario,
    default_macro_scenarios
)

from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)

from engine.advanced_risk import analyze_simulation


def prepare_macro_events(
    events,
    scenario,
    funding_event_names=()
):

    events = tuple(events)

    transformed = apply_macro_scenario(
        events,
        scenario,
        funding_event_names
    )

    multiplier = 1 + scenario.fx_shock_pct / 100

    prepared = tuple(
        replace(
            event,
            exchange_rate=event.exchange_rate * multiplier
        )
        if event.kind == "transfer"
        else event
        for event in transformed["events"]
    )

    # The existing Monte Carlo engine applies random
    # delays to the first chronological transfer.
    # Reject cases where macro delays reorder transfers.

    transfers = [
        event
        for event in prepared
        if event.kind == "transfer"
    ]

    if transfers and transfers[0].date > min(
        event.date for event in transfers
    ):
        raise ValueError(
            "Macro delay changes the first transfer. "
            "This schedule requires explicit transfer IDs."
        )

    return {
        **transformed,
        "events": prepared
    }


def evaluate_macro_risk(
    initial_home,
    initial_usd,
    events,
    scenario,
    config=None,
    funding_event_names=()
):

    if config is None:
        config = SimulationConfig()

    prepared = prepare_macro_events(
        events,
        scenario,
        funding_event_names
    )

    simulation = simulate_risk(
        initial_home,
        initial_usd,
        prepared["events"],
        config
    )

    metrics = analyze_simulation(simulation)

    return {
        "scenario_id": scenario.scenario_id,
        "scenario": scenario.name,

        "fx_shock_pct": scenario.fx_shock_pct,
        "expense_shock_pct":
            scenario.expense_shock_pct,
        "funding_shock_pct":
            scenario.funding_shock_pct,
        "transfer_delay_days":
            scenario.transfer_delay_days,

        "affected_funding_events":
            prepared["affected_funding_events"],

        "affected_expense_events":
            prepared["affected_expense_events"],

        "transfer_delayed":
            prepared["transfer_delayed"],

        "simulations": config.simulations,
        "seed": config.seed,

        **metrics,

        "scenarios": simulation["scenarios"]
    }


def compare_macro_risk(
    initial_home,
    initial_usd,
    events,
    config=None,
    scenarios=None,
    funding_event_names=()
):

    if config is None:
        config = SimulationConfig()

    events = tuple(events)
    funding_event_names = tuple(funding_event_names)

    if scenarios is None:
        scenarios = default_macro_scenarios()

    scenarios = tuple(scenarios)

    if not scenarios:
        raise ValueError("At least one scenario required")

    ids = [s.scenario_id for s in scenarios]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scenario IDs")

    baseline = evaluate_macro_risk(
        initial_home,
        initial_usd,
        events,
        MacroScenario("BASELINE", "Baseline"),
        config,
        funding_event_names
    )

    base_flags = [
        row["maximum_shortfall"] > 0
        or row["failed_transfers"] > 0
        for row in baseline["scenarios"]
    ]

    rows = []

    for scenario in scenarios:

        result = evaluate_macro_risk(
            initial_home,
            initial_usd,
            events,
            scenario,
            config,
            funding_event_names
        )

        current_flags = [
            row["maximum_shortfall"] > 0
            or row["failed_transfers"] > 0
            for row in result["scenarios"]
        ]

        # Verify common random draws before comparing
        # individual paired outcomes.

        for before, after in zip(
            baseline["scenarios"],
            result["scenarios"]
        ):

            for key in (
                "simulation",
                "fx_shock_pct",
                "emergency_cost",
                "transfer_delay_days"
            ):

                if before[key] != after[key]:
                    raise RuntimeError(
                        f"Paired simulation mismatch: {key}"
                    )

        worsened = sum(
            not a and b
            for a, b in zip(base_flags, current_flags)
        )

        improved = sum(
            a and not b
            for a, b in zip(base_flags, current_flags)
        )

        result["risk_change_pp"] = 100 * (
            result["financial_risk_probability"]
            - baseline["financial_risk_probability"]
        )

        result["expected_gap_change"] = (
            result["expected_funding_gap"]
            - baseline["expected_funding_gap"]
        )

        result["cvar95_change"] = (
            result["cvar95"] - baseline["cvar95"]
        )

        result["worsened_count"] = worsened
        result["improved_count"] = improved

        result["unchanged_count"] = (
            config.simulations - worsened - improved
        )

        # Keep the portfolio output compact.
        result.pop("scenarios")

        rows.append(result)

    return rows
