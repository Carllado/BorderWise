"""Intelligent economic data retrieval for BorderWise."""

import math

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from engine.fred_client import FredClient, FredError
from engine.economic_data import (
    EconomicDataError,
    normalize_observations,
)
from engine.economic_cache import (
    EconomicCache,
    EconomicCacheError,
    CacheEntry,
)


class DataSource(str, Enum):
    NETWORK = "network"
    FRESH_CACHE = "fresh_cache"
    STALE_CACHE = "stale_cache"


class EconomicServiceError(RuntimeError):
    """Economic data is unavailable."""


@dataclass(frozen=True)
class EconomicDataResult:
    entry: CacheEntry
    source: DataSource
    warnings: tuple[str, ...] = ()

    @property
    def series(self):
        return self.entry.series

    @property
    def is_stale(self):
        return self.source == DataSource.STALE_CACHE


class EconomicDataService:
    """Coordinate FRED retrieval, caching and fallback."""

    def __init__(
        self,
        cache=None,
        client_factory=FredClient,
        clock=None,
        max_stale_seconds=7 * 86400,
    ):
        if (
            isinstance(max_stale_seconds, bool)
            or not isinstance(max_stale_seconds, (int, float))
            or not math.isfinite(max_stale_seconds)
            or max_stale_seconds < 0
        ):
            raise ValueError("Invalid maximum stale age.")

        self.cache = (
            cache if cache is not None
            else EconomicCache()
        )

        self.client_factory = client_factory

        self.clock = (
            clock if clock is not None
            else lambda: datetime.now(timezone.utc)
        )

        self.max_stale_seconds = max_stale_seconds

    def get_series(
        self,
        series_id,
        start_date,
        end_date,
        *,
        force_refresh=False,
        allow_stale=True,
    ):
        warnings = []
        now = self.clock()

        if now.tzinfo is None:
            raise ValueError("Timezone-aware clock required.")

        # Validate and canonicalize the request.
        sid, start, end = self.cache.validate_request(
            series_id, start_date, end_date
        )

        cached = None

        try:
            cached = self.cache.load(sid, start, end)

        except EconomicCacheError:
            warnings.append(
                "Existing cache could not be read."
            )

        if (
            cached is not None
            and not force_refresh
            and cached.is_fresh(now)
        ):
            return EconomicDataResult(
                cached,
                DataSource.FRESH_CACHE,
                tuple(warnings),
            )

        # Create the API client only when needed.
        # Fresh cache reads require no API key.
        try:
            client = self.client_factory()

            records = client.get_observations(
                sid,
                start_date=start,
                end_date=end,
            )

            series = normalize_observations(sid, records)

            if not series.observations:
                raise EconomicDataError(
                    "No valid observations returned."
                )

            if any(
                not start <= datetime.fromisoformat(
                    row["date"]
                ).date() <= end
                for row in records
            ):
                raise EconomicDataError(
                    "Observation outside requested range."
                )

        except (FredError, EconomicDataError):
            warnings.append(
                "Economic data refresh failed."
            )

            if (
                allow_stale
                and cached is not None
                and 0 <= cached.age_seconds(self.clock())
                <= self.max_stale_seconds
            ):
                warnings.append(
                    "Previously cached data is being used."
                )

                return EconomicDataResult(
                    cached,
                    DataSource.STALE_CACHE,
                    tuple(warnings),
                )

            raise EconomicServiceError(
                "Economic data unavailable. "
                "No acceptable cached data exists."
            ) from None

        fetched_at = self.clock()

        try:
            entry = self.cache.save(
                sid,
                start,
                end,
                records,
                fetched_at=fetched_at,
            )

        except EconomicCacheError:
            # Valid network data remains usable even
            # when persistent storage is unavailable.
            warnings.append(
                "Retrieved data could not be saved to cache."
            )

            entry = CacheEntry(
                series,
                fetched_at,
                start,
                end,
            )

        return EconomicDataResult(
            entry,
            DataSource.NETWORK,
            tuple(warnings),
        )
