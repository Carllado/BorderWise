"""Historical education funding exposure analytics."""

import math

import pandas as pd

from engine.fx import (
    validate,
    transfer_cost,
    break_even_rate,
    funding_resilience,
    sensitivity_analysis,
)

from engine.market_chart_data import fx_rate_frame


DEFAULT_SHOCKS = (-10, -5, 0, 5, 10, 15, 20)


def validate_inputs(
    usd_amount,
    markup_pct,
    fixed_fee,
    available_funds,
):
    validate(usd_amount, "USD amount", positive=True)
    validate(markup_pct, "Markup")
    validate(fixed_fee, "Fixed fee")
    validate(available_funds, "Available funds")


def historical_funding_frame(
    indicator,
    usd_amount,
    markup_pct=0.0,
    fixed_fee=0.0,
):
    """Calculate comparable funding costs at each FX observation."""

    validate_inputs(
        usd_amount, markup_pct, fixed_fee, 0
    )

    frame = fx_rate_frame(indicator).copy()

    costs = [
        transfer_cost(
            usd_amount,
            rate,
            markup_pct,
            fixed_fee,
        )
        for rate in frame["exchange_rate"]
    ]

    for field in (
        "base_cost",
        "markup_cost",
        "fixed_fee",
        "total_fees",
        "total_cost",
    ):
        values = [
            getattr(cost, field)
            for cost in costs
        ]

        if not all(math.isfinite(v) for v in values):
            raise ValueError(
                "Funding cost exceeds numeric limits."
            )

        frame[field] = pd.Series(
            values,
            index=frame.index,
            dtype=float,
        )

    return frame


def analyze_funding_exposure(
    indicator,
    usd_amount,
    available_funds,
    markup_pct=0.0,
    fixed_fee=0.0,
    shocks=DEFAULT_SHOCKS,
):
    """Evaluate historical costs and current savings coverage."""

    validate_inputs(
        usd_amount,
        markup_pct,
        fixed_fee,
        available_funds,
    )

    frame = historical_funding_frame(
        indicator,
        usd_amount,
        markup_pct,
        fixed_fee,
    )

    if frame.empty:
        return None

    initial = frame.iloc[0]
    latest = frame.iloc[-1]

    initial_cost = float(initial["total_cost"])
    latest_cost = float(latest["total_cost"])
    latest_rate = float(latest["exchange_rate"])

    resilience = funding_resilience(
        available_funds,
        latest_cost,
    )

    threshold = break_even_rate(
        available_funds,
        usd_amount,
        markup_pct,
        fixed_fee,
    )

    scenarios = sensitivity_analysis(
        usd_amount=usd_amount,
        exchange_rate=latest_rate,
        available_funds=available_funds,
        markup_pct=markup_pct,
        fixed_fee=fixed_fee,
        shocks=shocks,
    )

    return {
        "currency": indicator.currency,
        "usd_amount": usd_amount,
        "available_funds": available_funds,
        "markup_pct": markup_pct,
        "fixed_fee": fixed_fee,
        "initial_date": initial["date"].date(),
        "latest_date": latest["date"].date(),
        "initial_rate": float(initial["exchange_rate"]),
        "latest_rate": latest_rate,
        "initial_cost": initial_cost,
        "latest_cost": latest_cost,
        "minimum_cost": float(frame["total_cost"].min()),
        "maximum_cost": float(frame["total_cost"].max()),
        "average_cost": float(frame["total_cost"].mean()),
        "additional_cost": latest_cost - initial_cost,
        "change_pct": (
            latest_cost / initial_cost - 1
        ) * 100,
        "base_cost": float(latest["base_cost"]),
        "markup_cost": float(latest["markup_cost"]),
        "total_fees": float(latest["total_fees"]),
        "break_even_rate": threshold,
        "fx_headroom_pct": (
            threshold / latest_rate - 1
        ) * 100,
        "observations": len(frame),
        "resilience": resilience,
        "scenarios": scenarios,
        "history": frame,
    }
