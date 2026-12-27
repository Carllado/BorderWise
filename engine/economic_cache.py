"""Persistent economic data cache for BorderWise."""

import hashlib
import json
import math
import os
import tempfile

from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from engine.economic_indicators import get_indicator
from engine.economic_data import (
    EconomicSeries,
    normalize_observations,
)


CACHE_VERSION = 1

DEFAULT_CACHE_DIR = (
    Path(__file__).resolve().parents[1]
    / ".economic_cache"
)


class EconomicCacheError(RuntimeError):
    """Economic cache storage or validation failure."""


@dataclass(frozen=True)
class CacheEntry:
    series: EconomicSeries
    fetched_at: datetime
    start_date: date
    end_date: date

    def age_seconds(self, now=None):
        now = now or datetime.now(timezone.utc)

        if now.tzinfo is None:
            raise ValueError("Timezone-aware datetime required.")

        return (now - self.fetched_at).total_seconds()

    def is_fresh(self, now=None, ttl_seconds=None):
        ttl = (
            default_ttl(self.series.indicator.series_id)
            if ttl_seconds is None
            else ttl_seconds
        )

        if (
            isinstance(ttl, bool)
            or not isinstance(ttl, (int, float))
            or not math.isfinite(ttl)
            or ttl <= 0
        ):
            raise ValueError("TTL must be positive and finite.")

        return 0 <= self.age_seconds(now) < ttl

    def observation_age_days(self, as_of=None):
        if self.series.latest is None:
            return None

        as_of = as_of or datetime.now(timezone.utc).date()

        return (as_of - self.series.latest.date).days


def default_ttl(series_id):
    indicator = get_indicator(series_id)

    return (
        6 * 60 * 60
        if indicator.frequency == "daily"
        else 24 * 60 * 60
    )


class EconomicCache:
    """Store and retrieve validated FRED observations."""

    def __init__(self, directory=DEFAULT_CACHE_DIR):
        self.directory = Path(directory)

    def validate_request(self, series_id, start_date, end_date):
        indicator = get_indicator(series_id)

        def parse(value):
            if type(value) is date:
                return value

            if isinstance(value, str):
                result = date.fromisoformat(value)

                if result.isoformat() == value:
                    return result

            raise ValueError("Expected YYYY-MM-DD date.")

        start = parse(start_date)
        end = parse(end_date)

        if start > end:
            raise ValueError("Invalid observation date range.")

        return indicator.series_id, start, end

    def path_for(self, series_id, start_date, end_date):
        sid, start, end = self.validate_request(
            series_id, start_date, end_date
        )

        identity = f"FRED|{sid}|{start}|{end}"

        digest = hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()[:24]

        return self.directory / f"{sid}_{digest}.json"

    def _validate_records(self, sid, start, end, records):
        series = normalize_observations(sid, records)

        if not series.observations:
            raise EconomicCacheError(
                "Cannot cache an empty economic series."
            )

        if any(
            not start <= date.fromisoformat(row["date"]) <= end
            for row in records
        ):
            raise EconomicCacheError(
                "Observation outside requested date range."
            )

        return series

    def save(
        self,
        series_id,
        start_date,
        end_date,
        records,
        fetched_at=None,
    ):
        sid, start, end = self.validate_request(
            series_id, start_date, end_date
        )

        series = self._validate_records(
            sid, start, end, records
        )

        timestamp = fetched_at or datetime.now(timezone.utc)

        if timestamp.tzinfo is None:
            raise ValueError("Timezone-aware datetime required.")

        timestamp = timestamp.astimezone(timezone.utc)

        # Preserve missing records, but discard unrelated fields.
        clean_records = [
            {"date": row["date"], "value": row["value"]}
            for row in records
        ]

        payload = {
            "schema_version": CACHE_VERSION,
            "source": "FRED",
            "series_id": sid,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "fetched_at": timestamp.isoformat(),
            "records": clean_records,
        }

        path = self.path_for(sid, start, end)
        temporary = None

        try:
            self.directory.mkdir(
                parents=True, exist_ok=True
            )

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.directory,
                suffix=".tmp",
                delete=False,
            ) as handle:
                temporary = Path(handle.name)

                json.dump(
                    payload,
                    handle,
                    allow_nan=False,
                    separators=(",", ":"),
                )

                handle.flush()
                os.fsync(handle.fileno())

            os.replace(temporary, path)

        except (OSError, ValueError, TypeError):
            raise EconomicCacheError(
                "Unable to write economic cache."
            ) from None

        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

        return CacheEntry(
            series, timestamp, start, end
        )

    def load(self, series_id, start_date, end_date):
        sid, start, end = self.validate_request(
            series_id, start_date, end_date
        )

        path = self.path_for(sid, start, end)

        try:
            payload = json.loads(
                path.read_text(encoding="utf-8")
            )

        except FileNotFoundError:
            return None

        except (OSError, ValueError, UnicodeError):
            raise EconomicCacheError(
                "Unable to read economic cache."
            ) from None

        try:
            if (
                payload["schema_version"] != CACHE_VERSION
                or payload["source"] != "FRED"
                or payload["series_id"] != sid
                or payload["start_date"] != start.isoformat()
                or payload["end_date"] != end.isoformat()
            ):
                raise ValueError

            timestamp = datetime.fromisoformat(
                payload["fetched_at"]
            )

            if timestamp.tzinfo is None:
                raise ValueError

            series = self._validate_records(
                sid, start, end, payload["records"]
            )

        except (KeyError, TypeError, ValueError):
            raise EconomicCacheError(
                "Invalid economic cache contents."
            ) from None

        return CacheEntry(
            series,
            timestamp.astimezone(timezone.utc),
            start,
            end,
        )
