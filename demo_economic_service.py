"""EXP-V15-005: Economic data service resilience."""

from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter

from engine.economic_indicators import list_indicators
from engine.economic_cache import EconomicCache
from engine.economic_service import (
    EconomicDataService,
    EconomicServiceError,
    DataSource,
)
from engine.fred_client import (
    FredClient,
    FredConnectionError,
)


START = "2023-01-01"
END = "2026-12-26"


def main():
    indicators = list_indicators()
    now = datetime.now(timezone.utc)

    requests = {"network": 0, "blocked": 0}
    results = []

    class CountingClient(FredClient):
        def get_observations(self, *args, **kwargs):
            requests["network"] += 1
            return super().get_observations(
                *args, **kwargs
            )

    def offline_factory():
        requests["blocked"] += 1

        raise FredConnectionError(
            "Simulated network outage."
        )

    print("=" * 72)
    print("BorderWise | EXP-V15-005")
    print("Economic Data Service Resilience")
    print("=" * 72)

    with TemporaryDirectory() as directory:
        cache = EconomicCache(
            Path(directory) / "cache"
        )

        empty_cache = EconomicCache(
            Path(directory) / "empty"
        )

        def run(
            label,
            clock,
            factory,
            expected,
            selected_cache=cache,
        ):
            service = EconomicDataService(
                cache=selected_cache,
                client_factory=factory,
                clock=lambda: clock,
            )

            passed = 0
            before = requests.copy()
            t0 = perf_counter()

            print(f"\n{label}")

            for indicator in indicators:
                sid = indicator.series_id

                try:
                    result = service.get_series(
                        sid, START, END
                    )

                    actual = result.source.value

                    if result.series.valid_records == 0:
                        actual = "invalid"

                except EconomicServiceError:
                    actual = "unavailable"

                success = actual == expected
                passed += int(success)

                print(
                    f"  {sid}: "
                    f"{'PASS' if success else 'FAIL'}"
                    f" | {actual}"
                )

            elapsed = perf_counter() - t0

            print(f"  Passed: {passed}/{len(indicators)}")

            print(
                "  Actual network requests:",
                requests["network"] - before["network"],
            )

            print(
                "  Simulated blocked attempts:",
                requests["blocked"] - before["blocked"],
            )

            print(f"  Elapsed: {elapsed:.6f}s")

            results.append((label, passed))

        run(
            "A - Cold start",
            now,
            CountingClient,
            DataSource.NETWORK.value,
        )

        run(
            "B - Fresh cache",
            now + timedelta(minutes=1),
            offline_factory,
            DataSource.FRESH_CACHE.value,
        )

        run(
            "C - Expired cache refresh",
            now + timedelta(hours=25),
            CountingClient,
            DataSource.NETWORK.value,
        )

        run(
            "D - Simulated network outage",
            now + timedelta(hours=50),
            offline_factory,
            DataSource.STALE_CACHE.value,
        )

        run(
            "E - Excessively old cache",
            now + timedelta(days=10),
            offline_factory,
            "unavailable",
        )

        run(
            "F - No cache and offline",
            now,
            offline_factory,
            "unavailable",
            selected_cache=empty_cache,
        )

    total_passed = sum(count for _, count in results)
    total_cases = len(indicators) * len(results)

    print("\n" + "=" * 72)
    print("EXPERIMENT SUMMARY")

    for label, passed in results:
        print(f"{label}: {passed}/{len(indicators)}")

    print(f"Total passed: {total_passed}/{total_cases}")
    print(f"Pass rate: {total_passed / total_cases:.2%}")
    print("Actual network requests:", requests["network"])
    print("Simulated blocked attempts:", requests["blocked"])
    print("=" * 72)

    if total_passed != total_cases:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
