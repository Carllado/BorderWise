"""
BorderWise V1.0
Core currency and financial resilience engine.

Exchange rates are expressed as home currency per USD.
Percentage inputs use percentage points:
0.5 means 0.5%, not 50%.
"""

from dataclasses import dataclass
from math import isfinite


def validate(value, name, positive=False):
    if not isfinite(value):
        raise ValueError(f"{name} must be finite.")

    if positive and value <= 0:
        raise ValueError(f"{name} must be positive.")

    if not positive and value < 0:
        raise ValueError(f"{name} cannot be negative.")


@dataclass(frozen=True)
class FXResult:
    usd_amount: float
    exchange_rate: float
    base_cost: float
    effective_rate: float
    markup_cost: float
    fixed_fee: float
    total_fees: float
    total_cost: float


def convert_currency(usd_amount, exchange_rate):
    """M01: Convert USD obligations into home currency."""

    validate(usd_amount, "USD amount")
    validate(exchange_rate, "Exchange rate", positive=True)

    return usd_amount * exchange_rate


def transfer_cost(
    usd_amount,
    exchange_rate,
    markup_pct=0.0,
    fixed_fee=0.0
):
    """M02: Calculate the full cost of a transfer."""

    base = convert_currency(usd_amount, exchange_rate)

    validate(markup_pct, "Exchange-rate markup")
    validate(fixed_fee, "Fixed fee")

    markup = base * markup_pct / 100
    effective_rate = exchange_rate * (1 + markup_pct / 100)

    return FXResult(
        usd_amount=usd_amount,
        exchange_rate=exchange_rate,
        base_cost=base,
        effective_rate=effective_rate,
        markup_cost=markup,
        fixed_fee=fixed_fee,
        total_fees=markup + fixed_fee,
        total_cost=base + markup + fixed_fee
    )


def stressed_rate(exchange_rate, shock_pct):
    """M03: Apply a percentage shock to an exchange rate."""

    validate(exchange_rate, "Exchange rate", positive=True)

    if not isfinite(shock_pct) or shock_pct <= -100:
        raise ValueError("Currency shock must exceed -100%.")

    return exchange_rate * (1 + shock_pct / 100)


def break_even_rate(
    available_funds,
    usd_amount,
    markup_pct=0.0,
    fixed_fee=0.0
):
    """M04: Maximum affordable exchange rate."""

    validate(available_funds, "Available funds")
    validate(usd_amount, "USD amount", positive=True)
    validate(markup_pct, "Exchange-rate markup")
    validate(fixed_fee, "Fixed fee")

    if available_funds <= fixed_fee:
        return 0.0

    return (
        (available_funds - fixed_fee)
        / (usd_amount * (1 + markup_pct / 100))
    )


def funding_resilience(available_funds, total_cost):
    """M05: Calculate funding coverage and shortfall."""

    validate(available_funds, "Available funds")
    validate(total_cost, "Total cost")

    buffer = available_funds - total_cost

    return {
        "available_funds": available_funds,
        "total_cost": total_cost,
        "buffer": buffer,
        "shortfall": max(0.0, -buffer),
        "surplus": max(0.0, buffer),
        "coverage_pct": (
            available_funds / total_cost * 100
            if total_cost > 0 else None
        ),
        "status": "FUNDED" if buffer >= 0 else "SHORTFALL"
    }


def sensitivity_analysis(
    usd_amount,
    exchange_rate,
    available_funds,
    markup_pct=0.0,
    fixed_fee=0.0,
    shocks=None
):
    """Evaluate financial outcomes across FX scenarios."""

    if shocks is None:
        shocks = [-10, -5, 0, 5, 10, 15, 20]

    baseline = transfer_cost(
        usd_amount, exchange_rate, markup_pct, fixed_fee
    )

    results = []

    for shock in shocks:
        rate = stressed_rate(exchange_rate, shock)

        cost = transfer_cost(
            usd_amount, rate, markup_pct, fixed_fee
        )

        resilience = funding_resilience(
            available_funds, cost.total_cost
        )

        results.append({
            "shock_pct": shock,
            "exchange_rate": rate,
            "total_cost": cost.total_cost,
            "additional_cost": (
                cost.total_cost - baseline.total_cost
            ),
            "buffer": resilience["buffer"],
            "shortfall": resilience["shortfall"],
            "coverage_pct": resilience["coverage_pct"],
            "status": resilience["status"]
        })

    return results
