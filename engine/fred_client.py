"""Secure FRED economic data acquisition client."""

import json
import math
import os
import re

from datetime import date
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from engine.economic_indicators import get_indicator


BASE_URL = "https://api.stlouisfed.org/fred"


class FredError(RuntimeError):
    """Base exception for FRED client failures."""


class FredConfigurationError(FredError):
    """Invalid or missing API configuration."""


class FredConnectionError(FredError):
    """Network connection or timeout failure."""


class FredResponseError(FredError):
    """Unexpected or invalid API response."""


class FredHTTPError(FredError):
    """HTTP request failure."""

    def __init__(self, status_code):
        self.status_code = status_code
        super().__init__(f"FRED request failed: HTTP {status_code}")


class FredClient:
    """Retrieve registered economic series from FRED."""

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float = 20.0,
    ):
        key = (
            os.getenv("FRED_API_KEY", "")
            if api_key is None
            else api_key
        )

        if not isinstance(key, str):
            raise FredConfigurationError("Invalid API key.")

        key = key.strip()

        if not re.fullmatch(r"[a-z0-9]{32}", key):
            raise FredConfigurationError(
                "Configure a valid FRED_API_KEY."
            )

        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise ValueError(
                "Timeout must be a positive finite number."
            )

        self._api_key = key
        self.timeout = float(timeout)

    def _request(self, endpoint, **params):
        params["api_key"] = self._api_key
        params["file_type"] = "json"

        url = (
            f"{BASE_URL}/{endpoint}?"
            + urlencode(params)
        )

        try:
            with urlopen(
                url, timeout=self.timeout
            ) as response:
                payload = json.load(response)

        except HTTPError as exc:
            raise FredHTTPError(exc.code) from None

        except (URLError, OSError, TimeoutError):
            raise FredConnectionError(
                "Unable to connect to FRED."
            ) from None

        except (ValueError, UnicodeError):
            raise FredResponseError(
                "FRED returned invalid JSON."
            ) from None

        if not isinstance(payload, dict):
            raise FredResponseError(
                "Unexpected FRED response structure."
            )

        if "error_code" in payload:
            raise FredResponseError(
                "FRED returned an API error."
            )

        return payload

    def get_metadata(self, series_id):
        indicator = get_indicator(series_id)

        payload = self._request(
            "series",
            series_id=indicator.series_id,
        )

        records = payload.get("seriess")

        if (
            not isinstance(records, list)
            or len(records) != 1
            or not isinstance(records[0], dict)
        ):
            raise FredResponseError(
                "Invalid series metadata."
            )

        record = records[0]

        if record.get("id") != indicator.series_id:
            raise FredResponseError(
                "Unexpected series identifier."
            )

        return record

    def get_observations(
        self,
        series_id,
        start_date=None,
        end_date=None,
        limit=100000,
        offset=0,
        sort_order="asc",
    ):
        indicator = get_indicator(series_id)

        if (
            type(limit) is not int
            or not 1 <= limit <= 100000
        ):
            raise ValueError(
                "Limit must be between 1 and 100000."
            )

        if type(offset) is not int or offset < 0:
            raise ValueError(
                "Offset must be a nonnegative integer."
            )

        if sort_order not in ("asc", "desc"):
            raise ValueError(
                "Sort order must be asc or desc."
            )

        def parse_date(value):
            if value is None:
                return None

            if type(value) is date:
                return value

            if isinstance(value, str):
                parsed = date.fromisoformat(value)

                if parsed.isoformat() == value:
                    return parsed

            raise ValueError(
                "Dates must use YYYY-MM-DD format."
            )

        start = parse_date(start_date)
        end = parse_date(end_date)

        if start and end and start > end:
            raise ValueError(
                "Start date must not exceed end date."
            )

        params = {
            "series_id": indicator.series_id,
            "limit": limit,
            "offset": offset,
            "sort_order": sort_order,
        }

        if start:
            params["observation_start"] = start.isoformat()

        if end:
            params["observation_end"] = end.isoformat()

        payload = self._request(
            "series/observations",
            **params,
        )

        records = payload.get("observations")

        if not isinstance(records, list):
            raise FredResponseError(
                "Invalid observations response."
            )

        if any(
            not isinstance(row, dict)
            or not {"date", "value"} <= row.keys()
            for row in records
        ):
            raise FredResponseError(
                "Invalid observation record."
            )

        return records
