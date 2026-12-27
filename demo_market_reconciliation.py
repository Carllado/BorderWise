"""EXP-V15-018: Independent historical numerical reconciliation."""

import json
import math
import statistics
from decimal import Decimal
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

from engine.economic_cache import EconomicCache
from engine.economic_service import EconomicDataService
from engine.fred_client import FredConnectionError
from engine.market_intelligence import MarketIntelligence


START = "2023-01-01"
END = "2026-12-26"

OUTPUT = Path(
    ".economic_cache/experiments/EXP-V15-018"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

cache = EconomicCache()

ids = [
    "DEXTAUS", "DEXJPUS", "DEXINUS", "DEXKOUS",
    "FEDFUNDS", "CPIAUCSL", "UNRATE", "DGS10",
]

entries = {
    sid: cache.load(sid, START, END)
    for sid in ids
}

assert all(entries.values()), "Required cache missing"

# Use a controlled historical clock so cache age
# does not depend on when this experiment is run.
now = max(
    entry.fetched_at
    for entry in entries.values()
) + timedelta(seconds=1)

factory = Mock(
    side_effect=FredConnectionError(
        "Network disabled for reconciliation"
    )
)

service = EconomicDataService(
    cache=cache,
    client_factory=factory,
    clock=lambda: now,
)

snapshot = MarketIntelligence(
    service=service,
    clock=lambda: now,
).build_snapshot(
    START,
    END,
    usd_amount=27000,
)

assert snapshot.available_count == 8

results = []


def check(name, actual, expected):
    passed = math.isclose(
        float(actual),
        float(expected),
        rel_tol=1e-9,
        abs_tol=1e-7,
    )

    results.append({
        "check": name,
        "actual": float(actual),
        "expected": float(expected),
        "passed": passed,
    })

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{name} | {float(actual):,.6f}"
    )


print("=" * 70)
print("EXP-V15-018 | NUMERICAL RECONCILIATION")
print("=" * 70)

for sid in ids[:4]:
    item = snapshot.get(sid)

    path = cache.path_for(sid, START, END)
    raw = json.loads(path.read_text())["records"]

    observations = sorted(
        (row["date"], Decimal(str(row["value"])))
        for row in raw
        if row["value"] not in (None, "", ".")
    )

    values = [value for _, value in observations]

    first = values[0]
    last = values[-1]

    returns = [
        math.log(float(b / a))
        for a, b in zip(values, values[1:])
    ]

    volatility = (
        statistics.stdev(returns)
        * math.sqrt(252)
        * 100
    )

    recent = (
        statistics.stdev(returns[-30:])
        * math.sqrt(252)
        * 100
    )

    print(f"\n===== {item.currency} =====")

    check(
        "Latest reference rate",
        item.latest_value,
        last,
    )

    check(
        "Observation count",
        item.valid_records,
        len(values),
    )

    check(
        "Minimum historical rate",
        item.fx.minimum_rate,
        min(values),
    )

    check(
        "Maximum historical rate",
        item.fx.maximum_rate,
        max(values),
    )

    check(
        "Average historical rate",
        item.fx.average_rate,
        sum(values) / len(values),
    )

    check(
        "Historical FX change (%)",
        item.fx.exchange_rate_change_pct,
        (last / first - 1) * 100,
    )

    check(
        "Home currency value change (%)",
        item.fx.home_currency_change_pct,
        (first / last - 1) * 100,
    )

    check(
        "Annualized volatility (%)",
        item.fx.annualized_volatility_pct,
        volatility,
    )

    check(
        "Recent rolling volatility (%)",
        item.rolling_volatility_pct,
        recent,
    )

    print(
        "Independent funding requirement:",
        f"{last * Decimal(27000):,.2f}",
        item.currency,
    )


print("\n===== MACROECONOMIC INDICATORS =====")

for sid in ids[4:]:
    item = snapshot.get(sid)

    raw = json.loads(
        cache.path_for(
            sid, START, END
        ).read_text()
    )["records"]

    observations = sorted(
        (
            datetime.fromisoformat(row["date"]),
            Decimal(str(row["value"])),
        )
        for row in raw
        if row["value"] not in (None, "", ".")
    )

    check(
        f"{sid}: latest observation",
        item.latest_value,
        observations[-1][1],
    )

    check(
        f"{sid}: valid records",
        item.valid_records,
        len(observations),
    )

    if sid == "CPIAUCSL":
        monthly = {
            (day.year, day.month): value
            for day, value in observations
        }

        day, value = observations[-1]

        previous = monthly[
            (day.year - 1, day.month)
        ]

        check(
            "CPI year-over-year inflation",
            item.yoy_inflation_pct,
            (value / previous - 1) * 100,
        )

    else:
        change = (
            observations[-1][1]
            - observations[-2][1]
        ) * 100

        check(
            f"{sid}: basis-point change",
            item.change_basis_points,
            change,
        )


print("\n===== DATA QUALITY =====")

for sid in ids:
    item = snapshot.get(sid)

    raw = json.loads(
        cache.path_for(
            sid, START, END
        ).read_text()
    )["records"]

    missing = sum(
        row["value"] in (None, "", ".")
        for row in raw
    )

    check(
        f"{sid}: missing records",
        item.missing_records,
        missing,
    )


passed = sum(
    item["passed"] for item in results
)

report = {
    "experiment": "EXP-V15-018",
    "historical_start": START,
    "historical_end": END,
    "checks": results,
    "passed": passed,
    "total": len(results),
    "real_network_requests": 0,
}

(OUTPUT / "validation_report.json").write_text(
    json.dumps(report, indent=2)
)

print("\n===== FINAL RESULTS =====")
print(f"Checks: {passed}/{len(results)}")
print("Real network requests: 0")
print("Report:", OUTPUT / "validation_report.json")

assert passed == len(results)
