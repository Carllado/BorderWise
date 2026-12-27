"""EXP-V15-006: Historical quantitative market analysis."""

import math

from engine.economic_indicators import list_indicators
from engine.economic_service import EconomicDataService

from engine.market_analytics import (
    fx_statistics,
    rolling_fx_volatility,
    funding_exposure,
    year_over_year_inflation,
    rate_change_basis_points,
)


START = "2023-01-01"
END = "2026-12-26"

FX_IDS = {
    "DEXTAUS": "TWD",
    "DEXJPUS": "JPY",
    "DEXINUS": "INR",
    "DEXKOUS": "KRW",
}

USD_PAYMENT = 27000


def main():
    service = EconomicDataService()

    passed = 0
    ranking = []

    print("=" * 72)
    print("BorderWise | EXP-V15-006")
    print("Historical Quantitative Market Analysis")
    print("=" * 72)

    for indicator in list_indicators():
        sid = indicator.series_id

        result = service.get_series(
            sid, START, END
        )

        series = result.series

        print(f"\n{indicator.name} ({sid})")
        print("  Data source:", result.source.value)
        print("  Latest observation:", series.latest.date)
        print("  Valid observations:", series.valid_records)

        for warning in result.warnings:
            print("  Warning:", warning)

        if sid in FX_IDS:
            stats = fx_statistics(series)

            rolling = rolling_fx_volatility(
                series, window=30
            )

            exposure = funding_exposure(
                series, USD_PAYMENT
            )

            currency = FX_IDS[sid]

            assert math.isfinite(
                stats.annualized_volatility_pct
            )

            assert stats.annualized_volatility_pct >= 0

            assert (
                exposure.minimum_cost
                <= exposure.latest_cost
                <= exposure.maximum_cost
            )

            ranking.append(
                (
                    currency,
                    stats.annualized_volatility_pct,
                )
            )

            print("  Initial rate:", stats.initial_rate)
            print("  Latest rate:", stats.latest_rate)
            print("  Minimum rate:", stats.minimum_rate)
            print("  Maximum rate:", stats.maximum_rate)

            print(
                f"  FX rate change: "
                f"{stats.exchange_rate_change_pct:+.4f}%"
            )

            print(
                f"  Home currency value change: "
                f"{stats.home_currency_change_pct:+.4f}%"
            )

            print(
                f"  Daily volatility: "
                f"{stats.daily_volatility_pct:.4f}%"
            )

            print(
                f"  Annualized volatility: "
                f"{stats.annualized_volatility_pct:.4f}%"
            )

            print(
                f"  Latest 30-return volatility: "
                f"{rolling[-1][1]:.4f}%"
            )

            print(
                f"  FX quote maximum drawdown: "
                f"{stats.maximum_drawdown_pct:.4f}%"
            )

            print(
                f"  Initial funding cost: "
                f"{exposure.initial_cost:,.2f} {currency}"
            )

            print(
                f"  Latest funding cost: "
                f"{exposure.latest_cost:,.2f} {currency}"
            )

            print(
                f"  Funding cost change: "
                f"{exposure.cost_change:+,.2f} {currency}"
            )

            print(
                f"  Historical funding cost range: "
                f"{exposure.minimum_cost:,.2f} - "
                f"{exposure.maximum_cost:,.2f} {currency}"
            )

        elif sid == "CPIAUCSL":
            inflation = year_over_year_inflation(
                series
            )

            latest_date, latest_value = inflation[-1]

            assert math.isfinite(latest_value)

            print("  Latest CPI:", series.latest.value)
            print("  Inflation observation:", latest_date)

            print(
                f"  Latest YoY inflation: "
                f"{latest_value:.4f}%"
            )

            print(
                "  Valid YoY comparisons:",
                len(inflation),
            )

        else:
            changes = rate_change_basis_points(
                series
            )

            latest_date, latest_change = changes[-1]

            assert math.isfinite(latest_change)

            print(
                f"  Latest rate: "
                f"{series.latest.value:.4f}%"
            )

            print("  Change observation:", latest_date)

            print(
                f"  Latest observation change: "
                f"{latest_change:+.2f} basis points"
            )

        print("  Status: PASS")

        passed += 1

    print("\n" + "=" * 72)
    print("HISTORICAL FX VOLATILITY COMPARISON")
    print("=" * 72)

    for index, (currency, volatility) in enumerate(
        sorted(ranking, key=lambda item: item[1]),
        start=1,
    ):
        print(
            f"{index}. {currency}: "
            f"{volatility:.4f}% annualized"
        )

    print("\n" + "=" * 72)
    print("EXPERIMENT SUMMARY")
    print("Historical window:", START, "to", END)
    print(f"Illustrative USD obligation: ${USD_PAYMENT:,}")
    print(f"Passed: {passed}/8")
    print(f"Pass rate: {passed / 8:.2%}")
    print("Historical statistics are not forecasts.")
    print("=" * 72)


if __name__ == "__main__":
    main()
