import io
import json

from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, parse_qs
from unittest.mock import patch

import pytest

from engine.fred_client import (
    FredClient,
    FredConfigurationError,
    FredConnectionError,
    FredResponseError,
    FredHTTPError,
)


# Synthetic test credential, not a real API key.
TEST_KEY = "a" * 32


def mock_response(payload):
    return io.BytesIO(
        json.dumps(payload).encode("utf-8")
    )


@pytest.fixture
def client():
    return FredClient(api_key=TEST_KEY)


def test_explicit_api_key():
    assert FredClient(TEST_KEY).timeout == 20.0


def test_environment_api_key(monkeypatch):
    monkeypatch.setenv("FRED_API_KEY", TEST_KEY)
    assert isinstance(FredClient(), FredClient)


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("FRED_API_KEY", raising=False)

    with pytest.raises(FredConfigurationError):
        FredClient()


@pytest.mark.parametrize(
    "key", ["", "short", "A" * 32, 123]
)
def test_invalid_api_key(key):
    with pytest.raises(FredConfigurationError):
        FredClient(key)


@pytest.mark.parametrize(
    "timeout", [0, -1, float("inf"), float("nan"), True]
)
def test_invalid_timeout(timeout):
    with pytest.raises(ValueError):
        FredClient(TEST_KEY, timeout=timeout)


def test_get_metadata(client):
    payload = {
        "seriess": [{
            "id": "DEXTAUS",
            "title": "Taiwan Dollar",
            "frequency": "Daily",
        }]
    }

    with patch(
        "engine.fred_client.urlopen",
        return_value=mock_response(payload),
    ):
        result = client.get_metadata("DEXTAUS")

    assert result["id"] == "DEXTAUS"
    assert result["frequency"] == "Daily"


def test_metadata_series_mismatch(client):
    payload = {"seriess": [{"id": "WRONG"}]}

    with patch(
        "engine.fred_client.urlopen",
        return_value=mock_response(payload),
    ):
        with pytest.raises(FredResponseError):
            client.get_metadata("DEXTAUS")


def test_empty_metadata(client):
    with patch(
        "engine.fred_client.urlopen",
        return_value=mock_response({"seriess": []}),
    ):
        with pytest.raises(FredResponseError):
            client.get_metadata("DEXTAUS")


def test_observations(client):
    rows = [
        {"date": "2026-01-02", "value": "32.5"},
        {"date": "2026-01-05", "value": "."},
    ]

    with patch(
        "engine.fred_client.urlopen",
        return_value=mock_response({
            "observations": rows
        }),
    ):
        result = client.get_observations("DEXTAUS")

    assert result == rows


def test_request_parameters(client):
    with patch(
        "engine.fred_client.urlopen",
        return_value=mock_response({
            "observations": []
        }),
    ) as mocked:
        client.get_observations(
            "DEXTAUS",
            start_date="2025-01-01",
            end_date="2025-12-31",
            limit=500,
            offset=10,
            sort_order="desc",
        )

    url = mocked.call_args.args[0]
    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    assert parsed.scheme == "https"
    assert parsed.netloc == "api.stlouisfed.org"
    assert parsed.path == "/fred/series/observations"
    assert params["api_key"] == [TEST_KEY]
    assert params["file_type"] == ["json"]
    assert params["series_id"] == ["DEXTAUS"]
    assert params["observation_start"] == ["2025-01-01"]
    assert params["observation_end"] == ["2025-12-31"]
    assert params["limit"] == ["500"]
    assert params["offset"] == ["10"]
    assert params["sort_order"] == ["desc"]
    assert mocked.call_args.kwargs["timeout"] == 20.0


def test_invalid_date_range(client):
    with pytest.raises(ValueError):
        client.get_observations(
            "DEXTAUS",
            start_date="2026-12-31",
            end_date="2026-01-01",
        )


@pytest.mark.parametrize(
    "value", ["invalid", "2026-02-30", "20260101"]
)
def test_invalid_date(client, value):
    with pytest.raises(ValueError):
        client.get_observations(
            "DEXTAUS", start_date=value
        )


@pytest.mark.parametrize(
    "limit", [0, -1, 100001, 1.5, True]
)
def test_invalid_limit(client, limit):
    with pytest.raises(ValueError):
        client.get_observations(
            "DEXTAUS", limit=limit
        )


@pytest.mark.parametrize("offset", [-1, 1.5, True])
def test_invalid_offset(client, offset):
    with pytest.raises(ValueError):
        client.get_observations(
            "DEXTAUS", offset=offset
        )


def test_invalid_sort_order(client):
    with pytest.raises(ValueError):
        client.get_observations(
            "DEXTAUS", sort_order="invalid"
        )


def test_unknown_series(client):
    with patch("engine.fred_client.urlopen") as mocked:
        with pytest.raises(ValueError):
            client.get_metadata("UNKNOWN")

        mocked.assert_not_called()


@pytest.mark.parametrize("status", [400, 403, 429, 500, 503])
def test_http_errors(client, status):
    error = HTTPError(
        f"https://example.com?api_key={TEST_KEY}",
        status,
        "Error",
        None,
        None,
    )

    with patch(
        "engine.fred_client.urlopen",
        side_effect=error,
    ):
        with pytest.raises(FredHTTPError) as exc:
            client.get_metadata("DEXTAUS")

    assert exc.value.status_code == status
    assert TEST_KEY not in str(exc.value)


@pytest.mark.parametrize(
    "error",
    [
        URLError("Connection failed"),
        TimeoutError("Timed out"),
        OSError("Network unavailable"),
    ],
)
def test_connection_errors(client, error):
    with patch(
        "engine.fred_client.urlopen",
        side_effect=error,
    ):
        with pytest.raises(FredConnectionError):
            client.get_metadata("DEXTAUS")


def test_invalid_json(client):
    with patch(
        "engine.fred_client.urlopen",
        return_value=io.BytesIO(b"invalid JSON"),
    ):
        with pytest.raises(FredResponseError):
            client.get_metadata("DEXTAUS")


@pytest.mark.parametrize(
    "payload",
    [
        [],
        None,
        {"error_code": 400},
        {},
        {"observations": "invalid"},
        {"observations": [{"date": "2026-01-01"}]},
    ],
)
def test_invalid_response(client, payload):
    with patch(
        "engine.fred_client.urlopen",
        return_value=mock_response(payload),
    ):
        with pytest.raises(FredResponseError):
            client.get_observations("DEXTAUS")


def test_credentials_not_in_repr(client):
    assert TEST_KEY not in repr(client)


def test_empty_observations(client):
    with patch(
        "engine.fred_client.urlopen",
        return_value=mock_response({
            "observations": []
        }),
    ):
        assert client.get_observations("DEXTAUS") == []
