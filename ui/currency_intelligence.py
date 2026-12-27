"""Historical currency intelligence interface."""

import math

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.market_chart_data import (
    fx_rate_frame,
    rolling_volatility_frame,
)


def format_percent(value):
    if value is None or not math.isfinite(value):
        return "Unavailable"

    return f"{value:.2f}%"


def historical_volatility(frame):
    """Annualized sample volatility of valid log returns."""

    if len(frame) < 3:
        return None

    rates = frame["exchange_rate"]

    returns = rates.map(math.log).diff().dropna()

    return float(
        returns.std(ddof=1) * math.sqrt(252) * 100
    )


def currency_summary(indicator):
    frame = fx_rate_frame(indicator)

    if frame.empty:
        return None

    rates = frame["exchange_rate"]

    initial = float(rates.iloc[0])
    latest = float(rates.iloc[-1])

    rolling = rolling_volatility_frame(indicator)

    recent = (
        float(
            rolling["annualized_volatility_pct"].iloc[-1]
        )
        if not rolling.empty else None
    )

    return {
        "initial": initial,
        "latest": latest,
        "minimum": float(rates.min()),
        "maximum": float(rates.max()),
        "mean": float(rates.mean()),
        "change_pct": (latest / initial - 1) * 100,
        "currency_value_change_pct": (
            initial / latest - 1
        ) * 100,
        "volatility_pct": historical_volatility(frame),
        "recent_volatility_pct": recent,
        "observations": len(frame),
        "first_date": frame["date"].iloc[0].date(),
        "latest_date": frame["date"].iloc[-1].date(),
    }


def render_currency_intelligence(snapshot):
    st.subheader("Currency Intelligence")

    st.write(
        "Explore historical exchange-rate movements, "
        "volatility and their implications for "
        "international education funding."
    )

    available = {
        item.currency: item
        for item in snapshot.fx_indicators
        if item.available and item.history
    }

    if not available:
        st.info(
            "No historical currency observations "
            "are currently available."
        )
        return

    currency = st.selectbox(
        "Select home currency",
        options=list(available),
        key="market_currency_selection",
    )

    indicator = available[currency]

    summary = currency_summary(indicator)

    rates = fx_rate_frame(indicator)
    rolling = rolling_volatility_frame(indicator)

    st.caption(
        f"{indicator.name} | "
        f"{summary['first_date']} to "
        f"{summary['latest_date']} | "
        f"{summary['observations']:,} observations"
    )

    columns = st.columns(4)

    columns[0].metric(
        "Latest reference rate",
        f"{summary['latest']:,.2f}",
    )

    columns[1].metric(
        "Historical FX change",
        f"{summary['change_pct']:+.2f}%",
    )

    columns[2].metric(
        "Annualized volatility",
        format_percent(summary["volatility_pct"]),
    )

    columns[3].metric(
        "Recent rolling volatility",
        format_percent(
            summary["recent_volatility_pct"]
        ),
    )

    st.caption(
        f"Exchange rates are expressed in "
        f"{currency} per USD. Recent volatility "
        "uses the latest 30 valid observation returns."
    )

    st.markdown("### Historical exchange rate")

    figure = px.line(
        rates,
        x="date",
        y="exchange_rate",
        labels={
            "date": "Observation date",
            "exchange_rate": f"{currency} per USD",
        },
    )

    figure.add_hline(
        y=summary["mean"],
        line_dash="dash",
        line_color="gray",
        annotation_text="Historical mean",
    )

    figure.update_traces(
        line_color="#2563EB",
        line_width=2,
    )

    figure.update_layout(
        template="plotly_white",
        height=430,
        hovermode="x unified",
        xaxis={
            "rangeslider": {"visible": True},
            "rangeselector": {
                "buttons": [
                    {
                        "count": 1,
                        "label": "1M",
                        "step": "month",
                        "stepmode": "backward",
                    },
                    {
                        "count": 3,
                        "label": "3M",
                        "step": "month",
                        "stepmode": "backward",
                    },
                    {
                        "count": 6,
                        "label": "6M",
                        "step": "month",
                        "stepmode": "backward",
                    },
                    {
                        "count": 1,
                        "label": "1Y",
                        "step": "year",
                        "stepmode": "backward",
                    },
                    {"step": "all", "label": "All"},
                ]
            },
        },
    )

    st.plotly_chart(
        figure,
        width="stretch",
        key="market_currency_rate_chart",
    )

    st.caption(
        "Chart zoom controls change the visible period, "
        "not the full-period summary statistics."
    )

    columns = st.columns(3)

    columns[0].metric(
        "Historical minimum",
        f"{summary['minimum']:,.2f}",
    )

    columns[1].metric(
        "Historical maximum",
        f"{summary['maximum']:,.2f}",
    )

    columns[2].metric(
        "Historical average",
        f"{summary['mean']:,.2f}",
    )

    st.markdown("### Rolling currency volatility")

    if rolling.empty:
        st.info(
            "Insufficient observations for "
            "30-return rolling volatility."
        )

    else:
        figure = px.line(
            rolling,
            x="date",
            y="annualized_volatility_pct",
            labels={
                "date": "Observation date",
                "annualized_volatility_pct":
                    "Annualized volatility (%)",
            },
        )

        figure.update_traces(
            line_color="#D97706",
            line_width=2,
        )

        figure.update_layout(
            template="plotly_white",
            height=360,
            hovermode="x unified",
        )

        if summary["volatility_pct"] is not None:
            figure.add_hline(
                y=summary["volatility_pct"],
                line_dash="dash",
                line_color="gray",
                annotation_text="Full-period volatility",
            )

        st.plotly_chart(
            figure,
            width="stretch",
            key="market_currency_volatility_chart",
        )

    st.markdown("### Cross-currency volatility")

    records = []

    for item in available.values():
        stats = currency_summary(item)

        if stats["volatility_pct"] is not None:
            records.append({
                "Currency": item.currency,
                "Period": "Full historical period",
                "Volatility": stats["volatility_pct"],
            })

        if stats["recent_volatility_pct"] is not None:
            records.append({
                "Currency": item.currency,
                "Period": "Recent 30 returns",
                "Volatility":
                    stats["recent_volatility_pct"],
            })

    if records:
        comparison = pd.DataFrame(records)

        figure = px.bar(
            comparison,
            x="Currency",
            y="Volatility",
            color="Period",
            barmode="group",
            labels={
                "Volatility": "Annualized volatility (%)"
            },
            color_discrete_map={
                "Full historical period": "#2563EB",
                "Recent 30 returns": "#94A3B8",
            },
        )

        figure.update_layout(
            template="plotly_white",
            height=350,
            legend_title_text="",
        )

        st.plotly_chart(
            figure,
            width="stretch",
            key="market_currency_comparison_chart",
        )

        st.caption(
            "Currencies may have different valid "
            "observation dates within the requested period."
        )

    st.markdown("### Financial interpretation")

    change = summary["change_pct"]

    if change > 0:
        st.warning(
            f"The home-currency cost of one USD "
            f"increased by {change:.2f}% over "
            "the observed historical period."
        )

    elif change < 0:
        st.success(
            f"The home-currency cost of one USD "
            f"decreased by {abs(change):.2f}% over "
            "the observed historical period."
        )

    else:
        st.info(
            "The initial and latest observed "
            "exchange rates are equal."
        )

    st.write(
        f"The value of one {currency} in USD "
        f"changed by "
        f"{summary['currency_value_change_pct']:+.2f}% "
        "over the same period."
    )

    st.caption(
        "Higher historical volatility indicates "
        "greater observed exchange-rate variability. "
        "It does not establish the direction or "
        "magnitude of future exchange-rate movements."
    )

    st.download_button(
        "Download historical exchange rates (CSV)",
        data=rates.to_csv(index=False).encode("utf-8"),
        file_name=f"BorderWise_{currency}_FX_history.csv",
        mime="text/csv",
        key="market_currency_csv",
    )

    if not rolling.empty:
        st.download_button(
            "Download rolling volatility (CSV)",
            data=rolling.to_csv(index=False).encode("utf-8"),
            file_name=f"BorderWise_{currency}_volatility.csv",
            mime="text/csv",
            key="market_volatility_csv",
        )

    st.caption(
        "Source: FRED historical reference observations. "
        "Volatility uses successive valid log returns "
        "and an approximate 252-period annualization. "
        "Missing observations are not interpolated."
    )
