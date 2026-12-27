"""Chart-ready market intelligence data."""

import math

import pandas as pd

from engine.market_analytics import (
    MarketAnalyticsError,
    positive_number,
)


def _frame(points, column):
    frame = pd.DataFrame(
        points,
        columns=["date", column],
    )

    frame["date"] = pd.to_datetime(frame["date"])

    frame[column] = frame[column].astype(float)

    return frame


def observation_frame(indicator):
    """Historical economic observations."""

    return _frame(
        indicator.history,
        "value",
    )


def fx_rate_frame(indicator):
    """Historical home-currency-per-USD quotations."""

    if indicator.currency is None:
        raise MarketAnalyticsError(
            "Expected an FX indicator."
        )

    return _frame(
        indicator.history,
        "exchange_rate",
    )


def normalized_fx_frame(indicator):
    """Exchange-rate index, with first observation = 100."""

    frame = fx_rate_frame(indicator)

    if frame.empty:
        frame["index"] = pd.Series(dtype=float)
        return frame

    initial = float(frame["exchange_rate"].iloc[0])

    if initial <= 0 or not math.isfinite(initial):
        raise MarketAnalyticsError(
            "Invalid initial exchange rate."
        )

    frame["index"] = (
        frame["exchange_rate"] / initial * 100
    )

    return frame


def rolling_volatility_frame(indicator):
    """Historical annualized rolling volatility."""

    if indicator.currency is None:
        raise MarketAnalyticsError(
            "Expected an FX indicator."
        )

    return _frame(
        indicator.rolling_volatility_history,
        "annualized_volatility_pct",
    )


def funding_cost_frame(indicator, usd_amount):
    """Historical reference funding requirements."""

    amount = positive_number(
        usd_amount, "USD amount"
    )

    frame = fx_rate_frame(indicator)

    frame["funding_cost"] = (
        frame["exchange_rate"] * amount
    )

    if not all(
        math.isfinite(value)
        for value in frame["funding_cost"]
    ):
        raise MarketAnalyticsError(
            "Funding cost exceeds numeric limits."
        )

    return frame


def inflation_frame(indicator):
    """Historical year-over-year CPI inflation."""

    if indicator.series_id != "CPIAUCSL":
        raise MarketAnalyticsError(
            "Expected US CPI observations."
        )

    return _frame(
        indicator.inflation_history,
        "inflation_pct",
    )


def rate_change_frame(indicator):
    """Changes between successive rate observations."""

    if indicator.series_id not in {
        "FEDFUNDS", "UNRATE", "DGS10"
    }:
        raise MarketAnalyticsError(
            "Expected a percentage-based indicator."
        )

    return _frame(
        indicator.rate_change_history,
        "change_basis_points",
    )


def fx_comparison_frame(snapshot):
    """Normalized FX histories using a common base date."""

    columns = [
        "date",
        "currency",
        "exchange_rate",
        "index",
    ]

    indicators = [
        item
        for item in snapshot.fx_indicators
        if item.available and item.history
    ]

    if not indicators:
        return pd.DataFrame(columns=columns)

    common_dates = set.intersection(
        *[
            {day for day, _ in item.history}
            for item in indicators
        ]
    )

    if not common_dates:
        return pd.DataFrame(columns=columns)

    base_date = min(common_dates)

    frames = []

    for item in indicators:
        frame = fx_rate_frame(item)

        frame = frame.loc[
            frame["date"] >= pd.Timestamp(base_date)
        ].copy()

        initial = float(
            frame["exchange_rate"].iloc[0]
        )

        frame["currency"] = item.currency

        frame["index"] = (
            frame["exchange_rate"] / initial * 100
        )

        frames.append(frame[columns])

    return pd.concat(
        frames,
        ignore_index=True,
    )
