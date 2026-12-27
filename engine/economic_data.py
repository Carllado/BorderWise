"""Validated economic time series for BorderWise."""

import math

from dataclasses import dataclass
from datetime import date

from engine.economic_indicators import (
    EconomicIndicator,
    get_indicator,
)


class EconomicDataError(ValueError):
    """Invalid economic observation data."""


@dataclass(frozen=True)
class EconomicObservation:
    date: date
    value: float


@dataclass(frozen=True)
class EconomicSeries:
    indicator: EconomicIndicator
    observations: tuple[EconomicObservation, ...]
    total_records: int
    missing_records: int

    @property
    def valid_records(self) -> int:
        return len(self.observations)

    @property
    def completeness(self) -> float:
        if self.total_records == 0:
            return 0.0

        return self.valid_records / self.total_records

    @property
    def first(self) -> EconomicObservation | None:
        return (
            self.observations[0]
            if self.observations else None
        )

    @property
    def latest(self) -> EconomicObservation | None:
        return (
            self.observations[-1]
            if self.observations else None
        )

    @property
    def minimum(self) -> float | None:
        return min(
            (row.value for row in self.observations),
            default=None,
        )

    @property
    def maximum(self) -> float | None:
        return max(
            (row.value for row in self.observations),
            default=None,
        )

    def to_records(self) -> list[dict]:
        return [
            {
                "date": row.date.isoformat(),
                "value": row.value,
            }
            for row in self.observations
        ]


def normalize_observations(
    series_id: str,
    records: list[dict],
) -> EconomicSeries:
    """Normalize raw FRED observations.

    Explicit missing values are excluded and counted.
    Malformed records and duplicate dates are rejected.
    Missing observations are never interpolated.
    """

    indicator = get_indicator(series_id)

    if not isinstance(records, list):
        raise EconomicDataError(
            "Observations must be a list."
        )

    observations = []
    seen_dates = set()
    missing = 0

    for index, row in enumerate(records):

        if (
            not isinstance(row, dict)
            or "date" not in row
            or "value" not in row
        ):
            raise EconomicDataError(
                f"Invalid observation record at index {index}."
            )

        raw_date = row["date"]

        try:
            if not isinstance(raw_date, str):
                raise ValueError

            observation_date = date.fromisoformat(raw_date)

            if observation_date.isoformat() != raw_date:
                raise ValueError

        except (ValueError, TypeError):
            raise EconomicDataError(
                f"Invalid observation date at index {index}."
            ) from None

        if observation_date in seen_dates:
            raise EconomicDataError(
                f"Duplicate observation date: {observation_date}."
            )

        seen_dates.add(observation_date)

        raw_value = row["value"]

        if raw_value is None or (
            isinstance(raw_value, str)
            and raw_value.strip() in ("", ".")
        ):
            missing += 1
            continue

        if (
            isinstance(raw_value, bool)
            or not isinstance(raw_value, (str, int, float))
        ):
            raise EconomicDataError(
                f"Invalid observation value at index {index}."
            )

        try:
            value = float(raw_value)

        except (ValueError, TypeError, OverflowError):
            raise EconomicDataError(
                f"Invalid observation value at index {index}."
            ) from None

        if not math.isfinite(value):
            raise EconomicDataError(
                f"Nonfinite observation at index {index}."
            )

        if (
            indicator.category in ("exchange_rate", "inflation")
            and value <= 0
        ):
            raise EconomicDataError(
                f"Expected a positive value at index {index}."
            )

        if (
            indicator.category == "labor_market"
            and not 0 <= value <= 100
        ):
            raise EconomicDataError(
                f"Invalid unemployment rate at index {index}."
            )

        observations.append(
            EconomicObservation(
                date=observation_date,
                value=value,
            )
        )

    observations.sort(key=lambda row: row.date)

    return EconomicSeries(
        indicator=indicator,
        observations=tuple(observations),
        total_records=len(records),
        missing_records=missing,
    )
