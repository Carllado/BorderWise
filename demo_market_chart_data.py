"""EXP-V15-008: Historical market visualization."""

from pathlib import Path
from time import perf_counter

import plotly.express as px
import plotly.io as pio

from engine.market_intelligence import MarketIntelligence

from engine.market_chart_data import (
    fx_rate_frame,
    fx_comparison_frame,
    rolling_volatility_frame,
    funding_cost_frame,
    inflation_frame,
    observation_frame,
)


START = "2023-01-01"
END = "2026-12-26"
USD_AMOUNT = 27000


def main():
    t0 = perf_counter()

    snapshot = MarketIntelligence().build_snapshot(
        START,
        END,
        usd_amount=USD_AMOUNT,
    )

    figures = []

    print("=" * 72)
    print("BorderWise | EXP-V15-008")
    print("Historical Market Visualization")
    print("=" * 72)

    comparison = fx_comparison_frame(snapshot)

    assert not comparison.empty
    assert comparison["currency"].nunique() == 4

    figures.append(
        px.line(
            comparison,
            x="date",
            y="index",
            color="currency",
            title="Normalized FX Comparison",
            labels={"index": "Exchange-rate index"},
        )
    )

    print("Comparison records:", len(comparison))

    for item in snapshot.fx_indicators:
        assert item.available

        rates = fx_rate_frame(item)
        volatility = rolling_volatility_frame(item)
        costs = funding_cost_frame(item, USD_AMOUNT)

        assert len(rates) == item.valid_records
        assert len(costs) == len(rates)

        assert len(volatility) == len(rates) - 30

        print(f"\n{item.currency}")
        print("  Source:", item.source)
        print("  Latest observation:", item.latest_date)
        print("  FX observations:", len(rates))
        print("  Volatility observations:", len(volatility))
        print("  Funding observations:", len(costs))

        figures.append(
            px.line(
                rates,
                x="date",
                y="exchange_rate",
                title=f"{item.currency} per USD",
            )
        )

        figures.append(
            px.line(
                volatility,
                x="date",
                y="annualized_volatility_pct",
                title=(
                    f"{item.currency} | "
                    "30-return Annualized Volatility"
                ),
            )
        )

        figures.append(
            px.line(
                costs,
                x="date",
                y="funding_cost",
                title=(
                    f"{item.currency} | "
                    f"Funding ${USD_AMOUNT:,} USD"
                ),
            )
        )

    cpi = snapshot.get("CPIAUCSL")
    inflation = inflation_frame(cpi)

    assert not inflation.empty

    figures.append(
        px.line(
            inflation,
            x="date",
            y="inflation_pct",
            title="US Year-over-Year CPI Inflation",
        )
    )

    for sid in ["FEDFUNDS", "UNRATE", "DGS10"]:
        item = snapshot.get(sid)
        frame = observation_frame(item)

        assert not frame.empty

        figures.append(
            px.line(
                frame,
                x="date",
                y="value",
                title=item.name,
                labels={"value": "Percent"},
            )
        )

    parts = [
        "<!DOCTYPE html>",
        "<html><head>",
        '<meta charset="utf-8">',
        "<title>BorderWise Market Intelligence</title>",
        "<style>",
        "body{font-family:system-ui,sans-serif;",
        "max-width:1200px;margin:40px auto;padding:20px;}",
        "h1{color:#183153;}",
        "</style></head><body>",
        "<h1>BorderWise Market Intelligence</h1>",
        "<p>EXP-V15-008 | Historical visualization</p>",
        f"<p>Requested period: {START} to {END}</p>",
        "<p>Source: FRED via BorderWise.</p>",
        "<p>Historical observations are not forecasts.",
        "Funding costs exclude fees and spreads.</p>",
        "<h2>Data provenance</h2>",
        "<ul>",
    ]

    for item in snapshot.indicators:
        parts.append(
            f"<li>{item.series_id}: "
            f"{item.source}; latest observation "
            f"{item.latest_date}</li>"
        )

    parts.append("</ul>")

    for index, figure in enumerate(figures):
        figure.update_layout(
            template="plotly_white",
            height=420,
        )

        parts.append(
            pio.to_html(
                figure,
                full_html=False,
                include_plotlyjs=(index == 0),
            )
        )

    parts.append("</body></html>")

    output = Path(
        ".economic_cache/experiments/"
        "EXP-V15-008_market_charts.html"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output.write_text(
        "\n".join(parts),
        encoding="utf-8",
    )

    elapsed = perf_counter() - t0

    print("\n" + "=" * 72)
    print("EXPERIMENT SUMMARY")
    print("Available indicators:", snapshot.available_count)
    print("Charts generated:", len(figures))
    print("Output:", output)
    print("HTML bytes:", output.stat().st_size)
    print(f"Execution time: {elapsed:.4f}s")

    assert len(figures) == 17

    print("VISUALIZATION VALIDATION: PASS")
    print("=" * 72)


if __name__ == "__main__":
    main()
