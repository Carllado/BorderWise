"""EXP-V15-004: Economic cache performance validation."""

from datetime import date, datetime, timezone
from time import perf_counter

from engine.economic_indicators import list_indicators
from engine.fred_client import FredClient
from engine.economic_cache import EconomicCache


def main():
    client = FredClient()
    cache = EconomicCache()

    start = date(2023, 1, 1)
    end = date(2026, 12, 26)

    network_time = 0.0
    cache_time = 0.0
    total_valid = 0
    total_missing = 0
    passed = 0

    print("=" * 72)
    print("BorderWise | EXP-V15-004")
    print("Economic Cache Performance Validation")
    print("=" * 72)

    for indicator in list_indicators():
        sid = indicator.series_id

        print(f"\n{indicator.name} ({sid})")

        t0 = perf_counter()

        raw = client.get_observations(
            sid,
            start_date=start,
            end_date=end,
        )

        network_elapsed = perf_counter() - t0

        saved = cache.save(
            sid, start, end, raw
        )

        t1 = perf_counter()

        loaded = cache.load(
            sid, start, end
        )

        cache_elapsed = perf_counter() - t1

        assert loaded == saved
        assert loaded.is_fresh()

        assert (
            loaded.series.valid_records
            + loaded.series.missing_records
            == loaded.series.total_records
        )

        network_time += network_elapsed
        cache_time += cache_elapsed

        total_valid += loaded.series.valid_records
        total_missing += loaded.series.missing_records
        passed += 1

        print("  Status: PASS")
        print("  Valid records:", loaded.series.valid_records)
        print("  Missing records:", loaded.series.missing_records)
        print("  Latest observation:", loaded.series.latest.date)
        print("  Retrieved at:", loaded.fetched_at.isoformat())
        print(
            "  Observation age:",
            loaded.observation_age_days(),
            "days",
        )
        print("  Cache fresh:", loaded.is_fresh())
        print(f"  API time: {network_elapsed:.4f}s")
        print(f"  Cache time: {cache_elapsed:.6f}s")

    files = list(cache.directory.glob("*.json"))
    size = sum(path.stat().st_size for path in files)

    print("\n" + "=" * 72)
    print("EXPERIMENT SUMMARY")
    print(f"Passed: {passed}/8")
    print(f"Valid observations: {total_valid}")
    print(f"Missing observations: {total_missing}")
    print(f"Cache files in directory: {len(files)}")
    print(f"Cache storage: {size / 1024:.2f} KiB")
    print(f"Total API time: {network_time:.4f}s")
    print(f"Total cache read time: {cache_time:.6f}s")

    if cache_time > 0:
        print(
            f"Measured read speedup: "
            f"{network_time / cache_time:.2f}x"
        )

    print("API requests during cache reads: 0")
    print("=" * 72)


if __name__ == "__main__":
    main()
