"""BorderWise V8.1 advanced quantitative risk analytics.

All results are conditional on the underlying simulation
assumptions. Funding gaps are measured in USD.
"""

from math import sqrt, isfinite
from statistics import NormalDist

import numpy as np

from engine.monte_carlo import empirical_percentile


def validate_losses(losses):
    """Validate a one-dimensional nonnegative loss sample."""

    values = np.asarray(losses, dtype=float)

    if values.ndim != 1 or values.size == 0:
        raise ValueError("A nonempty 1D loss sample is required.")

    if not np.all(np.isfinite(values)):
        raise ValueError("Losses must be finite.")

    if np.any(values < 0):
        raise ValueError("Losses cannot be negative.")

    return values


def validate_confidence(confidence):
    if not isfinite(confidence) or not 0 < confidence < 1:
        raise ValueError("Confidence must be between 0 and 1.")


def value_at_risk(losses, confidence=0.95):
    """Nearest-rank empirical Value at Risk."""

    values = validate_losses(losses)
    validate_confidence(confidence)

    return empirical_percentile(values, confidence)


def conditional_value_at_risk(losses, confidence=0.95):
    """Average loss in the worst probability mass.

    Fractional observations are included when the
    tail probability does not correspond to an integer
    number of simulated outcomes.
    """

    values = validate_losses(losses)
    validate_confidence(confidence)

    ordered = np.sort(values)[::-1]

    tail_size = len(ordered) * (1 - confidence)

    whole = int(np.floor(tail_size))
    fraction = tail_size - whole

    total = float(np.sum(ordered[:whole]))

    if fraction > 0 and whole < len(ordered):
        total += fraction * ordered[whole]

    return float(total / tail_size)


def wilson_interval(successes, trials, confidence=0.95):
    """Wilson score interval for a binomial probability."""

    validate_confidence(confidence)

    if not isinstance(trials, int) or trials <= 0:
        raise ValueError("Trials must be a positive integer.")

    if (
        not isinstance(successes, int)
        or not 0 <= successes <= trials
    ):
        raise ValueError("Invalid success count.")

    p = successes / trials

    z = NormalDist().inv_cdf(
        1 - (1 - confidence) / 2
    )

    denominator = 1 + z**2 / trials

    center = (
        p + z**2 / (2 * trials)
    ) / denominator

    margin = (
        z * sqrt(
            p * (1 - p) / trials
            + z**2 / (4 * trials**2)
        )
    ) / denominator

    return {
        "estimate": p,
        "lower": max(0.0, center - margin),
        "upper": min(1.0, center + margin),
        "confidence": confidence,
        "trials": trials
    }


def severity_distribution(losses):
    """Mutually exclusive funding gap categories."""

    values = validate_losses(losses)

    categories = [
        ("No funding gap", values == 0),
        ("Up to $1,000",
         (values > 0) & (values <= 1000)),
        ("$1,000-$5,000",
         (values > 1000) & (values <= 5000)),
        ("$5,000-$10,000",
         (values > 5000) & (values <= 10000)),
        ("$10,000-$25,000",
         (values > 10000) & (values <= 25000)),
        ("Over $25,000", values > 25000)
    ]

    return [
        {
            "category": name,
            "count": int(np.sum(mask)),
            "probability": float(np.mean(mask))
        }
        for name, mask in categories
    ]


def analyze_losses(losses):
    """Calculate advanced metrics for a loss distribution."""

    values = validate_losses(losses)

    positive = values[values > 0]

    mean_loss = float(np.mean(values))

    cvar95 = conditional_value_at_risk(values, 0.95)

    return {
        "simulations": int(values.size),

        "shortfall_probability":
            float(np.mean(values > 0)),

        "expected_funding_gap": mean_loss,

        "conditional_funding_gap":
            float(np.mean(positive))
            if positive.size else 0.0,

        "var90": value_at_risk(values, 0.90),
        "var95": value_at_risk(values, 0.95),
        "var99": value_at_risk(values, 0.99),

        "cvar90":
            conditional_value_at_risk(values, 0.90),

        "cvar95": cvar95,

        "cvar99":
            conditional_value_at_risk(values, 0.99),

        "worst_funding_gap": float(np.max(values)),

        "tail_loss_concentration_pct":
            min(100.0, 100 * 0.05 * cvar95 / mean_loss)
            if mean_loss > 0 else 0.0,

        "shortfall_confidence_interval":
            wilson_interval(
                int(positive.size),
                int(values.size)
            ),

        "severity_distribution":
            severity_distribution(values)
    }


def analyze_simulation(simulation):
    """Extend existing Monte Carlo results without
    modifying the original simulation engine.
    """

    rows = simulation["scenarios"]

    if not rows:
        raise ValueError("Simulation records are required.")

    gaps = validate_losses([
        row["maximum_shortfall"]
        for row in rows
    ])

    failures = np.asarray([
        row["failed_transfers"] > 0
        for row in rows
    ], dtype=bool)

    shortages = gaps > 0

    any_risk = shortages | failures

    n = len(rows)

    metrics = analyze_losses(gaps)

    metrics.update({
        "transfer_failure_probability":
            float(np.mean(failures)),

        "financial_risk_probability":
            float(np.mean(any_risk)),

        "fully_funded_probability":
            float(np.mean(~any_risk)),

        "transfer_failure_confidence_interval":
            wilson_interval(
                int(np.sum(failures)), n
            ),

        "financial_risk_confidence_interval":
            wilson_interval(
                int(np.sum(any_risk)), n
            ),

        "risk_overlap": {
            "neither": float(np.mean(~any_risk)),

            "shortfall_only":
                float(np.mean(shortages & ~failures)),

            "transfer_failure_only":
                float(np.mean(failures & ~shortages)),

            "both":
                float(np.mean(shortages & failures))
        }
    })

    return metrics
