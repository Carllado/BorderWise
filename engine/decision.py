"""BorderWise V5.0 financial intervention analysis."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from math import isfinite

from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)


@dataclass(frozen=True)
class Strategy:
    name: str
    advance_days: int = 0
    additional_usd: float = 0.0

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Strategy name is required")

        if (
            not isinstance(self.advance_days, int)
            or not 0 <= self.advance_days <= 90
        ):
            raise ValueError(
                "Advance days must be an integer from 0 to 90"
            )

        if (
            not isfinite(self.additional_usd)
            or self.additional_usd < 0
        ):
            raise ValueError(
                "Additional USD must be finite and nonnegative"
            )


def default_strategies():
    return [
        Strategy("Baseline"),
        Strategy("Transfer 3 days earlier", 3),
        Strategy("Transfer 7 days earlier", 7),
        Strategy("USD 2,500 reserve", 0, 2500),
        Strategy("USD 5,000 reserve", 0, 5000),
        Strategy("Combined strategy", 7, 2500)
    ]


def apply_strategy(events, strategy):
    """Advance only the first chronological transfer."""

    modified = list(events)

    transfer_indices = [
        i for i, event in enumerate(modified)
        if event.kind == "transfer"
    ]

    if strategy.advance_days and not transfer_indices:
        raise ValueError("No transfer available to advance")

    if transfer_indices and strategy.advance_days:
        first = min(
            transfer_indices,
            key=lambda i: modified[i].date
        )

        event = modified[first]

        new_date = (
            date.fromisoformat(event.date)
            - timedelta(days=strategy.advance_days)
        ).isoformat()

        modified[first] = replace(
            event,
            date=new_date
        )

    return modified


def evaluate_strategy(
    initial_home,
    initial_usd,
    events,
    config,
    strategy
):
    modified_events = apply_strategy(
        events,
        strategy
    )

    modified_config = replace(
        config,
        additional_usd=(
            config.additional_usd
            + strategy.additional_usd
        )
    )

    result = simulate_risk(
        initial_home,
        initial_usd,
        modified_events,
        modified_config
    )

    return {
        "strategy": strategy.name,
        "advance_days": strategy.advance_days,
        "additional_usd": strategy.additional_usd,
        "shortfall_probability":
            result["shortfall_probability"],
        "transfer_failure_probability":
            result["transfer_failure_probability"],
        "financial_risk_probability":
            result["financial_risk_probability"],
        "fully_funded_probability":
            result["fully_funded_probability"],
        "p95_shortfall":
            result["p95_shortfall"]
    }


def compare_strategies(
    initial_home,
    initial_usd,
    events,
    config=None,
    strategies=None
):
    """Compare interventions using a shared random seed."""

    if config is None:
        config = SimulationConfig()

    if strategies is None:
        strategies = default_strategies()

    events = tuple(events)
    strategies = list(strategies)

    baseline = evaluate_strategy(
        initial_home,
        initial_usd,
        events,
        config,
        Strategy("Baseline")
    )

    rows = []

    for strategy in strategies:
        if (
            strategy.name == "Baseline"
            and strategy.advance_days == 0
            and strategy.additional_usd == 0
        ):
            row = baseline.copy()
        else:
            row = evaluate_strategy(
                initial_home,
                initial_usd,
                events,
                config,
                strategy
            )

        row["risk_reduction_pp"] = 100 * (
            baseline["financial_risk_probability"]
            - row["financial_risk_probability"]
        )

        row["shortfall_reduction_pp"] = 100 * (
            baseline["shortfall_probability"]
            - row["shortfall_probability"]
        )

        row["p95_gap_reduction"] = (
            baseline["p95_shortfall"]
            - row["p95_shortfall"]
        )

        rows.append(row)

    return rows


def pareto_frontier(rows):
    """Find nondominated strategies across three objectives."""

    objectives = (
        "financial_risk_probability",
        "additional_usd",
        "advance_days"
    )

    frontier = []

    for i, candidate in enumerate(rows):
        dominated = False

        for j, alternative in enumerate(rows):
            if i == j:
                continue

            no_worse = all(
                alternative[key] <= candidate[key]
                for key in objectives
            )

            strictly_better = any(
                alternative[key] < candidate[key]
                for key in objectives
            )

            if no_worse and strictly_better:
                dominated = True
                break

        if not dominated:
            frontier.append(candidate)

    return frontier
