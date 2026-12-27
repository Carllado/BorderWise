"""EXP-V15-019: Market Intelligence performance benchmark."""

import hashlib
import json
import statistics
import time

from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock

from engine.economic_cache import EconomicCache
from engine.economic_service import EconomicDataService
from engine.fred_client import FredConnectionError
from engine.market_intelligence import MarketIntelligence
from engine.market_chart_data import (
    fx_comparison_frame,
    fx_rate_frame,
    rolling_volatility_frame,
    funding_cost_frame,
    observation_frame,
    inflation_frame,
    rate_change_frame,
)

START = "2023-01-01"
END = "2026-12-26"

RUNS = 30

OUTPUT = Path(
    ".economic_cache/experiments/EXP-V15-019"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

IDS = [
    "DEXTAUS", "DEXJPUS", "DEXINUS", "DEXKOUS",
    "FEDFUNDS", "CPIAUCSL", "UNRATE", "DGS10",
]

cache = EconomicCache()

entries = {
    sid: cache.load(sid, START, END)
    for sid in IDS
}

assert all(entries.values())

paths = [
    cache.path_for(sid, START, END)
    for sid in IDS
]

original_hashes = {
    path.name: hashlib.sha256(
        path.read_bytes()
    ).hexdigest()
    for path in paths
}

now = max(
    entry.fetched_at
    for entry in entries.values()
) + timedelta(seconds=1)

factory = Mock(
    side_effect=FredConnectionError(
        "Network disabled for benchmark"
    )
)

service = EconomicDataService(
    cache=cache,
    client_factory=factory,
    clock=lambda: now,
)

engine = MarketIntelligence(
    service=service,
    clock=lambda: now,
)


def measure(function):
    start = time.perf_counter()
    result = function()
    elapsed = (
        time.perf_counter() - start
    ) * 1000

    return result, elapsed


def summarize(values):
    ordered = sorted(values)

    p95_index = max(
        0,
        __import__("math").ceil(
            len(ordered) * 0.95
        ) - 1,
    )

    return {
        "runs": len(values),
        "minimum_ms": min(values),
        "median_ms": statistics.median(values),
        "mean_ms": statistics.mean(values),
        "p95_ms": ordered[p95_index],
        "maximum_ms": max(values),
    }


def prepare_charts(snapshot):
    frames = [
        fx_comparison_frame(snapshot)
    ]

    for item in snapshot.fx_indicators:
        frames.extend([
            fx_rate_frame(item),
            rolling_volatility_frame(item),
            funding_cost_frame(
                item, snapshot.usd_amount
            ),
        ])

    for sid in IDS[4:]:
        item = snapshot.get(sid)

        frames.append(
            observation_frame(item)
        )

        if sid == "CPIAUCSL":
            frames.append(
                inflation_frame(item)
            )
        else:
            frames.append(
                rate_change_frame(item)
            )

    return frames


print("=" * 70)
print("EXP-V15-019 | PERFORMANCE BENCHMARK")
print("=" * 70)

baseline = engine.build_snapshot(
    START, END, usd_amount=27000
)

assert baseline.available_count == 8

assert all(
    item.source == "fresh_cache"
    for item in baseline.indicators
), "Benchmark requires fresh-cache observations"

baseline_history = {
    item.series_id: item.history
    for item in baseline.indicators
}

snapshot_times = []
chart_times = []
amount_times = []

consistent = True

print("\n===== WARM-CACHE SNAPSHOTS =====")

for index in range(RUNS):
    snapshot, elapsed = measure(
        lambda: engine.build_snapshot(
            START, END, usd_amount=27000
        )
    )

    snapshot_times.append(elapsed)

    consistent &= (
        snapshot.available_count == 8
        and all(
            item.history
            == baseline_history[item.series_id]
            for item in snapshot.indicators
        )
    )

    print(
        f"Run {index + 1:02d}: "
        f"{elapsed:.3f} ms"
    )


print("\n===== CHART DATA PREPARATION =====")

for index in range(RUNS):
    frames, elapsed = measure(
        lambda: prepare_charts(baseline)
    )

    chart_times.append(elapsed)

    assert all(
        not frame.empty
        for frame in frames
    )

    print(
        f"Run {index + 1:02d}: "
        f"{elapsed:.3f} ms | "
        f"{len(frames)} data frames"
    )


print("\n===== FUNDING AMOUNT CHANGES =====")

for amount in [
    1000, 5000, 10000, 27000, 50000, 100000
]:
    snapshot, elapsed = measure(
        lambda: engine.build_snapshot(
            START, END, usd_amount=amount
        )
    )

    amount_times.append(elapsed)

    consistent &= (
        snapshot.usd_amount == amount
        and snapshot.available_count == 8
        and all(
            item.history
            == baseline_history[item.series_id]
            for item in snapshot.indicators
        )
    )

    print(
        f"USD {amount:>7,}: "
        f"{elapsed:.3f} ms"
    )


snapshot_stats = summarize(snapshot_times)
chart_stats = summarize(chart_times)
amount_stats = summarize(amount_times)

integrity = all(
    hashlib.sha256(
        path.read_bytes()
    ).hexdigest() == original_hashes[path.name]
    for path in paths
)

checks = {
    "snapshot_median_under_500ms": (
        snapshot_stats["median_ms"] < 500
    ),
    "snapshot_p95_under_1000ms": (
        snapshot_stats["p95_ms"] < 1000
    ),
    "chart_median_under_500ms": (
        chart_stats["median_ms"] < 500
    ),
    "zero_api_client_calls": (
        factory.call_count == 0
    ),
    "historical_data_consistency": consistent,
    "original_cache_preserved": integrity,
}

report = {
    "experiment": "EXP-V15-019",
    "snapshot_performance": snapshot_stats,
    "chart_performance": chart_stats,
    "amount_change_performance": amount_stats,
    "api_client_calls": factory.call_count,
    "checks": checks,
    "passed": sum(checks.values()),
    "total": len(checks),
}

(OUTPUT / "validation_report.json").write_text(
    json.dumps(report, indent=2)
)

print("\n===== PERFORMANCE SUMMARY =====")

for name, result in [
    ("Snapshot", snapshot_stats),
    ("Chart preparation", chart_stats),
    ("Funding amount change", amount_stats),
]:
    print(f"\n{name}")

    for key, value in result.items():
        print(f"  {key}: {value:.3f}")


print("\n===== ACCEPTANCE CHECKS =====")

for name, passed in checks.items():
    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{name}"
    )

print(
    f"\nChecks: "
    f"{sum(checks.values())}/{len(checks)}"
)

print("API client calls:", factory.call_count)
print("Original cache preserved:", integrity)
print("Report:", OUTPUT / "validation_report.json")

assert all(checks.values())
