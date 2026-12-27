"""EXP-V15-007: Integrated Market Intelligence."""

from time import perf_counter

from engine.market_intelligence import (
    MarketIntelligence,
)


START = "2023-01-01"
END = "2026-12-26"


def main():
    intelligence = MarketIntelligence()

    t0 = perf_counter()

    snapshot = intelligence.build_snapshot(
        START,
        END,
        usd_amount=27000,
    )

    elapsed = perf_counter() - t0

    print("=" * 72)
    print("BorderWise | EXP-V15-007")
    print("Integrated Market Intelligence")
    print("=" * 72)

    print("Generated at:", snapshot.generated_at)
    print("Historical start:", snapshot.start_date)
    print("Historical end:", snapshot.end_date)
    print(f"USD obligation: ${snapshot.usd_amount:,.2f}")

    for item in snapshot.indicators:
        print(f"\n{item.name} ({item.series_id})")
        print("  Available:", item.available)
        print("  Source:", item.source)
        print("  Retrieved at:", item.fetched_at)
        print("  Latest observation:", item.latest_date)
        print("  Latest value:", item.latest_value)
        print("  Valid records:", item.valid_records)
        print("  Missing records:", item.missing_records)
        print("  Observation age:", item.observation_age_days)
        print("  Cache age seconds:", item.cache_age_seconds)

        if item.completeness is not None:
            print(
                f"  Completeness: {item.completeness:.2%}"
            )

        if item.fx is not None:
            print(
                f"  Historical volatility: "
                f"{item.fx.annualized_volatility_pct:.4f}%"
            )

        if item.rolling_volatility_pct is not None:
            print(
                f"  Recent volatility: "
                f"{item.rolling_volatility_pct:.4f}%"
            )

        if item.exposure is not None:
            print(
                f"  Funding requirement: "
                f"{item.exposure.latest_cost:,.2f} "
                f"{item.currency}"
            )

        if item.yoy_inflation_pct is not None:
            print(
                f"  YoY inflation: "
                f"{item.yoy_inflation_pct:.4f}%"
            )
            print("  Inflation date:", item.yoy_inflation_date)

        if item.change_basis_points is not None:
            print(
                f"  Rate change: "
                f"{item.change_basis_points:+.2f} bps"
            )

        for warning in item.warnings:
            print("  Warning:", warning)

    print("\n" + "=" * 72)
    print("EXPERIMENT SUMMARY")
    print("Available:", snapshot.available_count)
    print("Unavailable:", snapshot.unavailable_count)
    print("Stale:", snapshot.stale_count)
    print(f"Coverage: {snapshot.coverage:.2%}")
    print("FX indicators:", len(snapshot.fx_indicators))
    print(f"Snapshot generation: {elapsed:.6f}s")
    print("=" * 72)

    assert snapshot.available_count == 8
    assert len(snapshot.fx_indicators) == 4

    assert all(
        item.fx is not None
        and item.exposure is not None
        and item.rolling_volatility_pct is not None
        for item in snapshot.fx_indicators
    )

    assert (
        snapshot.get("CPIAUCSL").yoy_inflation_pct
        is not None
    )

    print("INTEGRATION VALIDATION: PASS")


if __name__ == "__main__":
    main()
