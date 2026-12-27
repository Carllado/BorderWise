"""Historical quantitative market analytics for BorderWise."""

import math

from dataclasses import dataclass
from datetime import date

import numpy as np


class MarketAnalyticsError(ValueError):
    """Invalid input for historical market analytics."""


@dataclass(frozen=True)
class FXStatistics:
    start_date: date
    end_date: date
    observation_count: int
    return_count: int
    initial_rate: float
    latest_rate: float
    minimum_rate: float
    maximum_rate: float
    average_rate: float
    exchange_rate_change_pct: float
    home_currency_change_pct: float
    mean_log_return: float
    daily_volatility_pct: float
    annualized_volatility_pct: float
    maximum_drawdown_pct: float


@dataclass(frozen=True)
class FundingExposure:
    usd_amount: float
    initial_cost: float
    latest_cost: float
    minimum_cost: float
    maximum_cost: float
    average_cost: float
    cost_change: float
    cost_change_pct: float


def positive_number(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise MarketAnalyticsError(
            f"{name} must be positive and finite."
        )

    return float(value)


def extract_observations(series, minimum=2):
    observations = tuple(series.observations)

    if len(observations) < minimum:
        raise MarketAnalyticsError(
            f"At least {minimum} observations required."
        )

    dates = tuple(row.date for row in observations)

    if any(
        current <= previous
        for previous, current in zip(dates, dates[1:])
    ):
        raise MarketAnalyticsError(
            "Observations must be strictly chronological."
        )

    values = np.asarray(
        [row.value for row in observations],
        dtype=float,
    )

    if not np.all(np.isfinite(values)):
        raise MarketAnalyticsError(
            "Observations must be finite."
        )

    return dates, values


def extract_fx(series, minimum=2):
    if series.indicator.series_id not in {
        "DEXTAUS", "DEXJPUS", "DEXINUS", "DEXKOUS"
    }:
        raise MarketAnalyticsError(
            "Expected a supported FX series."
        )

    dates, values = extract_observations(
        series, minimum
    )

    if np.any(values <= 0):
        raise MarketAnalyticsError(
            "Exchange rates must be positive."
        )

    return dates, values


def fx_log_returns(series):
    dates, values = extract_fx(series)

    returns = np.diff(np.log(values))

    return tuple(
        (day, float(value))
        for day, value in zip(dates[1:], returns)
    )


def fx_statistics(series, trading_days=252):
    annualization = positive_number(
        trading_days, "Trading days"
    )

    dates, values = extract_fx(
        series, minimum=3
    )

    returns = np.diff(np.log(values))

    daily_vol = float(
        np.std(returns, ddof=1)
    )

    running_peak = np.maximum.accumulate(values)

    drawdowns = values / running_peak - 1

    initial = float(values[0])
    latest = float(values[-1])

    return FXStatistics(
        start_date=dates[0],
        end_date=dates[-1],
        observation_count=len(values),
        return_count=len(returns),
        initial_rate=initial,
        latest_rate=latest,
        minimum_rate=float(np.min(values)),
        maximum_rate=float(np.max(values)),
        average_rate=float(np.mean(values)),
        exchange_rate_change_pct=(
            latest / initial - 1
        ) * 100,
        home_currency_change_pct=(
            initial / latest - 1
        ) * 100,
        mean_log_return=float(np.mean(returns)),
        daily_volatility_pct=daily_vol * 100,
        annualized_volatility_pct=(
            daily_vol * math.sqrt(annualization) * 100
        ),
        maximum_drawdown_pct=(
            -float(np.min(drawdowns)) * 100
        ),
    )


def rolling_fx_volatility(
    series, window=30, trading_days=252
):
    if (
        isinstance(window, bool)
        or not isinstance(window, int)
        or window < 2
    ):
        raise MarketAnalyticsError(
            "Window must be an integer of at least two."
        )

    annualization = positive_number(
        trading_days, "Trading days"
    )

    dates, values = extract_fx(
        series, minimum=window + 1
    )

    returns = np.diff(np.log(values))

    output = []

    for end in range(window, len(returns) + 1):
        sample = returns[end - window:end]

        volatility = (
            float(np.std(sample, ddof=1))
            * math.sqrt(annualization)
            * 100
        )

        output.append(
            (dates[end], volatility)
        )

    return tuple(output)


def funding_exposure(series, usd_amount):
    amount = positive_number(
        usd_amount, "USD amount"
    )

    _, values = extract_fx(series)

    costs = values * amount

    initial = float(costs[0])
    latest = float(costs[-1])

    return FundingExposure(
        usd_amount=amount,
        initial_cost=initial,
        latest_cost=latest,
        minimum_cost=float(np.min(costs)),
        maximum_cost=float(np.max(costs)),
        average_cost=float(np.mean(costs)),
        cost_change=latest - initial,
        cost_change_pct=(
            latest / initial - 1
        ) * 100,
    )


def year_over_year_inflation(series):
    if series.indicator.series_id != "CPIAUCSL":
        raise MarketAnalyticsError(
            "Expected US CPI index observations."
        )

    dates, values = extract_observations(series)

    if np.any(values <= 0):
        raise MarketAnalyticsError(
            "CPI observations must be positive."
        )

    monthly = {}

    for day, value in zip(dates, values):
        key = (day.year, day.month)

        if key in monthly:
            raise MarketAnalyticsError(
                "Duplicate monthly observation."
            )

        monthly[key] = float(value)

    output = []

    for day, value in zip(dates, values):
        previous = monthly.get(
            (day.year - 1, day.month)
        )

        if previous is not None:
            output.append(
                (
                    day,
                    (float(value) / previous - 1) * 100,
                )
            )

    if not output:
        raise MarketAnalyticsError(
            "No matching year-over-year observations."
        )

    return tuple(output)


def rate_change_basis_points(series):
    if series.indicator.series_id not in {
        "FEDFUNDS", "UNRATE", "DGS10"
    }:
        raise MarketAnalyticsError(
            "Expected a percentage-based series."
        )

    dates, values = extract_observations(series)

    changes = np.diff(values) * 100

    return tuple(
        (day, float(change))
        for day, change in zip(dates[1:], changes)
    )
