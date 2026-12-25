"""
BorderWise V4.0
Monte Carlo financial risk simulation.

All probability estimates are conditional on
illustrative, user-configurable assumptions.
"""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from math import isfinite, ceil

import numpy as np

from engine.cashflow import project_cashflow
from engine.fx import validate


@dataclass(frozen=True)
class SimulationConfig:
    simulations: int = 10000
    fx_mean_pct: float = 0.0
    fx_std_pct: float = 5.0

    emergency_probability: float = 0.20
    emergency_min: float = 500.0
    emergency_mode: float = 2500.0
    emergency_max: float = 5000.0

    max_transfer_delay: int = 10
    additional_usd: float = 0.0
    seed: int = 42

    def __post_init__(self):
        if (
            not isinstance(self.simulations, int)
            or not 1 <= self.simulations <= 50000
        ):
            raise ValueError(
                "Simulations must be between 1 and 50000."
            )

        if (
            not isfinite(self.fx_mean_pct)
            or not -50 <= self.fx_mean_pct <= 50
        ):
            raise ValueError("Invalid FX mean.")

        validate(self.fx_std_pct, "FX standard deviation")

        if self.fx_std_pct > 50:
            raise ValueError("FX volatility exceeds model limit.")

        if not 0 <= self.emergency_probability <= 1:
            raise ValueError("Invalid emergency probability.")

        for value in (
            self.emergency_min,
            self.emergency_mode,
            self.emergency_max
        ):
            validate(value, "Emergency expense")

        if not (
            self.emergency_min
            <= self.emergency_mode
            <= self.emergency_max
        ):
            raise ValueError("Invalid emergency cost distribution.")

        if (
            not isinstance(self.max_transfer_delay, int)
            or not 0 <= self.max_transfer_delay <= 90
        ):
            raise ValueError("Invalid transfer delay.")

        validate(self.additional_usd, "Additional USD reserve")

        if not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("Invalid random seed.")


def empirical_percentile(values, probability):
    """Nearest-rank empirical percentile."""
    ordered = np.sort(values)
    index = max(0, ceil(len(ordered) * probability) - 1)
    return float(ordered[index])


def simulate_risk(
    initial_home,
    initial_usd,
    events,
    config=None
):
    """Evaluate randomized financial scenarios."""

    if config is None:
        config = SimulationConfig()

    validate(initial_home, "Initial home funding")
    validate(initial_usd, "Initial USD funding")

    events = sorted(
        events,
        key=lambda event: date.fromisoformat(event.date)
    )

    emergency_indices = [
        i for i, event in enumerate(events)
        if event.kind == "expense"
        and event.name.lower() == "emergency expense"
    ]

    if len(emergency_indices) > 1:
        raise ValueError("Multiple emergency events found.")

    if (
        config.emergency_probability > 0
        and not emergency_indices
    ):
        raise ValueError(
            "An emergency expense event is required."
        )

    first_transfer_index = next(
        (
            i for i, event in enumerate(events)
            if event.kind == "transfer"
        ),
        None
    )

    rng = np.random.default_rng(config.seed)
    n = config.simulations

    # M07: Random exchange-rate scenarios.
    shocks = rng.normal(
        config.fx_mean_pct,
        config.fx_std_pct,
        n
    )

    # Reject economically impossible exchange rates.
    invalid = shocks <= -100

    while np.any(invalid):
        shocks[invalid] = rng.normal(
            config.fx_mean_pct,
            config.fx_std_pct,
            int(np.sum(invalid))
        )
        invalid = shocks <= -100

    # M08: Emergency occurrence and severity.
    emergency_occurs = (
        rng.random(n) < config.emergency_probability
    )

    if config.emergency_min == config.emergency_max:
        severity = np.full(n, config.emergency_min)
    else:
        severity = rng.triangular(
            config.emergency_min,
            config.emergency_mode,
            config.emergency_max,
            n
        )

    emergencies = np.where(
        emergency_occurs,
        severity,
        0.0
    )

    # M09: Random transfer delays.
    delays = rng.integers(
        0,
        config.max_transfer_delay + 1,
        size=n
    )

    rows = []

    for i in range(n):
        scenario_events = list(events)

        if emergency_indices:
            index = emergency_indices[0]

            scenario_events[index] = replace(
                scenario_events[index],
                amount=float(emergencies[i])
            )

        if first_transfer_index is not None:
            index = first_transfer_index
            event = scenario_events[index]

            delayed_date = (
                date.fromisoformat(event.date)
                + timedelta(days=int(delays[i]))
            ).isoformat()

            scenario_events[index] = replace(
                event,
                date=delayed_date
            )

        # Reuse the validated V2.0 financial engine.
        result = project_cashflow(
            initial_home,
            initial_usd + config.additional_usd,
            scenario_events,
            fx_shock_pct=float(shocks[i])
        )

        rows.append({
            "simulation": i + 1,
            "fx_shock_pct": float(shocks[i]),
            "emergency_cost": float(emergencies[i]),
            "transfer_delay_days": (
                int(delays[i])
                if first_transfer_index is not None
                else 0
            ),
            "maximum_shortfall": result["maximum_shortfall"],
            "ending_usd": result["ending_usd"],
            "ending_home": result["ending_home"],
            "failed_transfers": result["failed_transfers"],
            "first_shortfall_date": result["first_shortfall_date"],
            "status": result["status"]
        })

    gaps = np.array([
        row["maximum_shortfall"] for row in rows
    ])

    failures = np.array([
        row["failed_transfers"] > 0 for row in rows
    ])

    ending_usd = np.array([
        row["ending_usd"] for row in rows
    ])

    ending_home = np.array([
        row["ending_home"] for row in rows
    ])

    shortage = gaps > 0
    any_risk = shortage | failures

    # M10: Probabilistic financial risk metrics.
    return {
        "simulations": n,
        "seed": config.seed,

        "shortfall_probability": float(np.mean(shortage)),
        "transfer_failure_probability": float(np.mean(failures)),
        "financial_risk_probability": float(np.mean(any_risk)),
        "fully_funded_probability": float(np.mean(~any_risk)),

        "mean_shortfall": float(np.mean(gaps)),
        "conditional_mean_shortfall": (
            float(np.mean(gaps[shortage]))
            if np.any(shortage)
            else 0.0
        ),

        "p50_shortfall": empirical_percentile(gaps, 0.50),
        "p90_shortfall": empirical_percentile(gaps, 0.90),
        "p95_shortfall": empirical_percentile(gaps, 0.95),
        "p99_shortfall": empirical_percentile(gaps, 0.99),

        "worst_shortfall": float(np.max(gaps)),

        "mean_ending_usd": float(np.mean(ending_usd)),
        "mean_ending_home": float(np.mean(ending_home)),

        "additional_usd": config.additional_usd,
        "scenarios": rows
    }
