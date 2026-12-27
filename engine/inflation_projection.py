"""Illustrative education cost inflation projections."""

import math
from dataclasses import dataclass


class InflationProjectionError(ValueError):
    """Invalid inflation projection assumptions."""


@dataclass(frozen=True)
class AnnualCost:
    year: int
    projected_cost: float
    additional_cost: float


@dataclass(frozen=True)
class InflationProjection:
    initial_cost: float
    annual_inflation_pct: float
    years: int
    annual_costs: tuple[AnnualCost, ...]
    final_cost: float
    additional_annual_cost: float
    cumulative_cost: float
    cumulative_additional_cost: float


def finite_number(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise InflationProjectionError(
            f"{name} must be a finite number."
        )

    return float(value)


def project_education_cost(
    initial_cost,
    annual_inflation_pct,
    years,
):
    cost = finite_number(initial_cost, "Initial cost")
    inflation = finite_number(
        annual_inflation_pct, "Annual inflation"
    )

    if cost <= 0:
        raise InflationProjectionError(
            "Initial cost must be positive."
        )

    if inflation <= -100:
        raise InflationProjectionError(
            "Inflation must exceed -100 percent."
        )

    if (
        isinstance(years, bool)
        or not isinstance(years, int)
        or not 1 <= years <= 50
    ):
        raise InflationProjectionError(
            "Years must be an integer from 1 to 50."
        )

    growth = 1 + inflation / 100
    records = []

    try:
        for year in range(years + 1):
            projected = cost * growth ** year

            if not math.isfinite(projected):
                raise InflationProjectionError(
                    "Projection exceeds numeric limits."
                )

            records.append(
                AnnualCost(
                    year=year,
                    projected_cost=projected,
                    additional_cost=projected - cost,
                )
            )

        cumulative = math.fsum(
            row.projected_cost
            for row in records[1:]
        )

        baseline = cost * years
        additional = cumulative - baseline

        if not all(
            math.isfinite(value)
            for value in (
                cumulative, baseline, additional
            )
        ):
            raise InflationProjectionError(
                "Cumulative cost exceeds numeric limits."
            )

    except OverflowError as exc:
        raise InflationProjectionError(
            "Projection exceeds numeric limits."
        ) from exc

    return InflationProjection(
        initial_cost=cost,
        annual_inflation_pct=inflation,
        years=years,
        annual_costs=tuple(records),
        final_cost=records[-1].projected_cost,
        additional_annual_cost=records[-1].additional_cost,
        cumulative_cost=cumulative,
        cumulative_additional_cost=additional,
    )
