"""EXP-V15-017: Market Intelligence resilience validation."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from engine.economic_cache import EconomicCache
from engine.economic_indicators import list_indicators
from engine.economic_service import EconomicDataService
from engine.fred_client import FredConnectionError
from engine.market_intelligence import MarketIntelligence


START = "2023-01-01"
END = "2026-12-26"

NOW = datetime(
    2026, 12, 27, 6, 30,
    tzinfo=timezone.utc,
)

OUTPUT = Path(
    ".economic_cache/experiments/EXP-V15-017"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

original = EconomicCache()

series_ids = [
    item.series_id
    for item in list_indicators()
]

assert len(series_ids) == 8

records = {}
original_hashes = {}
results = []

for sid in series_ids:
    path = original.path_for(sid, START, END)
    raw = path.read_bytes()

    original_hashes[sid] = hashlib.sha256(
        raw
    ).hexdigest()

    records[sid] = json.loads(raw)["records"]


def run_scenario(
    name,
    age_hours,
    expected_available,
    expected_stale,
    expected_attempts,
    *,
    include=None,
    corrupt=None,
    allow_stale=True,
):
    with TemporaryDirectory() as directory:
        cache = EconomicCache(directory)

        selected = (
            series_ids if include is None
            else include
        )

        for sid in selected:
            cache.save(
                sid,
                START,
                END,
                records[sid],
                fetched_at=NOW - timedelta(
                    hours=age_hours
                ),
            )

        if corrupt:
            cache.path_for(
                corrupt, START, END
            ).write_text("invalid JSON")

        client = Mock()

        client.get_observations.side_effect = (
            FredConnectionError(
                "Simulated network failure"
            )
        )

        factory = Mock(return_value=client)

        service = EconomicDataService(
            cache=cache,
            client_factory=factory,
            clock=lambda: NOW,
        )

        engine = MarketIntelligence(
            service=service,
            clock=lambda: NOW,
        )

        snapshot = engine.build_snapshot(
            START,
            END,
            usd_amount=27000,
            allow_stale=allow_stale,
        )

        attempts = (
            client.get_observations.call_count
        )

        checks = {
            "availability": (
                snapshot.available_count
                == expected_available
            ),
            "stale_count": (
                snapshot.stale_count
                == expected_stale
            ),
            "request_attempts": (
                attempts == expected_attempts
            ),
            "unavailable_not_fabricated": all(
                item.latest_value is None
                and not item.history
                for item in snapshot.indicators
                if not item.available
            ),
            "stale_warnings_present": all(
                bool(item.warnings)
                for item in snapshot.indicators
                if item.is_stale
            ),
            "client_factory_count": (
                factory.call_count
                == expected_attempts
            ),
        }

        passed = all(checks.values())

        results.append({
            "scenario": name,
            "available": snapshot.available_count,
            "stale": snapshot.stale_count,
            "api_attempts": attempts,
            "checks": checks,
            "passed": passed,
        })

        print(
            f"{'PASS' if passed else 'FAIL'} | "
            f"{name:32s} | "
            f"Available: {snapshot.available_count}/8 | "
            f"Stale: {snapshot.stale_count} | "
            f"Attempts: {attempts}"
        )

        for key, value in checks.items():
            if not value:
                print("  Failed:", key)


print("=" * 75)
print("EXP-V15-017 | RESILIENCE VALIDATION")
print("=" * 75)

run_scenario(
    "Fresh cache",
    1, 8, 0, 0,
)

run_scenario(
    "Daily cache expired",
    7, 8, 5, 5,
)

run_scenario(
    "All caches stale",
    25, 8, 8, 8,
)

run_scenario(
    "Partial cache availability",
    1, 4, 0, 4,
    include=[
        "DEXTAUS",
        "DEXJPUS",
        "DEXINUS",
        "DEXKOUS",
    ],
)

run_scenario(
    "Cache beyond seven days",
    169, 0, 0, 8,
)

run_scenario(
    "Empty cache",
    0, 0, 0, 8,
    include=[],
)

run_scenario(
    "Future-dated cache",
    -1, 0, 0, 8,
)

run_scenario(
    "Stale fallback disabled",
    25, 0, 0, 8,
    allow_stale=False,
)

run_scenario(
    "One corrupted cache",
    1, 7, 0, 1,
    corrupt="DEXTAUS",
)

run_scenario(
    "Exact seven-day boundary",
    168, 8, 8, 8,
)


integrity = all(
    hashlib.sha256(
        original.path_for(
            sid, START, END
        ).read_bytes()
    ).hexdigest() == original_hashes[sid]
    for sid in series_ids
)

passed = sum(
    item["passed"] for item in results
)

checks_passed = sum(
    sum(item["checks"].values())
    for item in results
)

checks_total = sum(
    len(item["checks"])
    for item in results
)

report = {
    "experiment": "EXP-V15-017",
    "simulated_clock": NOW.isoformat(),
    "scenarios": results,
    "scenarios_passed": passed,
    "scenarios_total": len(results),
    "checks_passed": checks_passed,
    "checks_total": checks_total,
    "original_cache_preserved": integrity,
    "real_network_requests": 0,
}

(OUTPUT / "validation_report.json").write_text(
    json.dumps(report, indent=2)
)

print("\n===== FINAL RESULTS =====")

print(f"Scenarios: {passed}/{len(results)}")
print(f"Checks: {checks_passed}/{checks_total}")
print("Original cache preserved:", integrity)
print("Real network requests: 0")
print("Report:", OUTPUT / "validation_report.json")

assert passed == len(results)
assert integrity
