"""Historical macroeconomic intelligence dashboard."""

import math

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.economic_indicators import get_indicator
from engine.inflation_projection import project_education_cost
from engine.market_chart_data import (
    observation_frame,
    inflation_frame,
    rate_change_frame,
)


MACRO_SERIES = (
    "FEDFUNDS",
    "CPIAUCSL",
    "UNRATE",
    "DGS10",
)

IMPLICATIONS = {
    "FEDFUNDS": (
        "The federal funds rate describes the US monetary "
        "policy environment. Changes may influence borrowing "
        "conditions, but this rate is not a student loan APR."
    ),
    "CPIAUCSL": (
        "Consumer price inflation provides context for "
        "changes in household purchasing power. Actual "
        "tuition, rent and education expenses may grow "
        "at different rates."
    ),
    "UNRATE": (
        "Unemployment provides context for the US labor "
        "market. It does not estimate an individual "
        "student's employment probability."
    ),
    "DGS10": (
        "The 10-year Treasury yield provides context for "
        "long-term interest rates and financing conditions. "
        "It is not a personalized loan quotation."
    ),
}


def format_value(value, suffix="", decimals=2):
    if value is None or not math.isfinite(value):
        return "Unavailable"

    return f"{value:,.{decimals}f}{suffix}"


def render_macro_overview(indicators):
    columns = st.columns(4)

    for column, sid in zip(columns, MACRO_SERIES):
        item = indicators.get(sid)

        with column:
            if item is None or not item.available:
                st.metric(
                    get_indicator(sid).name,
                    "Unavailable",
                )
                continue

            if sid == "CPIAUCSL":
                value = getattr(
                    item, "yoy_inflation_pct", None
                )

                st.metric(
                    "US CPI inflation (YoY)",
                    format_value(value, "%"),
                )

                st.caption(
                    "Inflation observation: "
                    f"{getattr(item, 'yoy_inflation_date', None) or 'Unavailable'}"
                )

                st.caption(
                    "CPI index: "
                    f"{format_value(item.latest_value, decimals=3)}"
                )

            else:
                st.metric(
                    item.name,
                    format_value(item.latest_value, "%"),
                )

                st.caption(
                    f"Observation: {item.latest_date}"
                )

            if item.source == "stale_cache":
                st.caption("Older cached data")


def render_indicator_explorer(indicators):
    st.subheader("Historical economic indicators")

    available = [
        sid for sid in MACRO_SERIES
        if sid in indicators
        and indicators[sid].available
        and indicators[sid].history
    ]

    if not available:
        st.info(
            "Historical macroeconomic observations "
            "are unavailable."
        )
        return

    sid = st.selectbox(
        "Select economic indicator",
        available,
        format_func=lambda value: get_indicator(value).name,
        key="market_macro_indicator",
    )

    item = indicators[sid]
    definition = get_indicator(sid)
    frame = observation_frame(item)

    unit = (
        "Index (1982-84 = 100)"
        if sid == "CPIAUCSL"
        else "Percent (%)"
    )

    columns = st.columns(3)

    columns[0].metric(
        "Macro historical minimum",
        format_value(frame["value"].min()),
    )

    columns[1].metric(
        "Macro historical maximum",
        format_value(frame["value"].max()),
    )

    columns[2].metric(
        "Macro historical average",
        format_value(frame["value"].mean()),
    )

    figure = px.line(
        frame,
        x="date",
        y="value",
        markers=len(frame) < 100,
        labels={
            "date": "Observation date",
            "value": unit,
        },
        title=definition.name,
    )

    figure.update_layout(
        template="plotly_white",
        height=400,
    )

    figure.update_xaxes(
        rangeslider_visible=True
    )

    st.plotly_chart(
        figure,
        width="stretch",
        key="market_macro_history_chart",
    )

    st.caption(
        f"Frequency: {definition.frequency.title()} | "
        f"Unit: {unit}"
    )

    st.info(IMPLICATIONS[sid])

    if sid != "CPIAUCSL":
        change = getattr(
            item, "change_basis_points", None
        )

        st.metric(
            "Latest observation change",
            format_value(change, " bps"),
        )

        st.caption(
            "Change between successive available "
            "observations. 100 basis points equal "
            "one percentage point."
        )

        if getattr(item, "rate_change_history", ()):
            changes = rate_change_frame(item)

            change_chart = px.bar(
                changes,
                x="date",
                y="change_basis_points",
                labels={
                    "date": "Observation date",
                    "change_basis_points": "Change (bps)",
                },
            )

            change_chart.update_layout(
                template="plotly_white",
                height=320,
            )

            st.plotly_chart(
                change_chart,
                width="stretch",
                key="market_macro_change_chart",
            )

    st.download_button(
        "Download economic observations",
        data=frame.to_csv(index=False),
        file_name=f"borderwise_{sid.lower()}.csv",
        mime="text/csv",
        key="market_macro_history_csv",
    )

    st.markdown(
        f"[Original FRED series]({definition.source_url})"
    )


def render_inflation_history(cpi):
    st.subheader("Historical inflation")

    if (
        cpi is None
        or not cpi.available
        or not getattr(cpi, "inflation_history", ())
    ):
        st.info(
            "Year-over-year inflation is unavailable "
            "for the selected historical period."
        )
        return

    frame = inflation_frame(cpi)

    figure = px.line(
        frame,
        x="date",
        y="inflation_pct",
        markers=True,
        labels={
            "date": "Observation month",
            "inflation_pct": "YoY inflation (%)",
        },
    )

    figure.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray",
    )

    figure.update_layout(
        template="plotly_white",
        height=360,
    )

    st.plotly_chart(
        figure,
        width="stretch",
        key="market_macro_inflation_chart",
    )

    st.caption(
        "Inflation compares CPI observations with "
        "the matching calendar month one year earlier. "
        "Missing observations are not interpolated."
    )

    st.download_button(
        "Download inflation history",
        data=frame.to_csv(index=False),
        file_name="borderwise_inflation_history.csv",
        mime="text/csv",
        key="market_macro_inflation_csv",
    )


def render_cost_projection(cpi):
    st.subheader("Education cost inflation projection")

    observed = (
        getattr(cpi, "yoy_inflation_pct", None)
        if cpi is not None and cpi.available
        else None
    )

    valid_reference = (
        observed is not None
        and math.isfinite(observed)
        and -20 <= observed <= 30
    )

    default_rate = (
        round(float(observed), 2)
        if valid_reference
        else 3.0
    )

    if valid_reference:
        st.caption(
            f"Historical CPI reference: {observed:.2f}% | "
            f"Observation: {getattr(cpi, 'yoy_inflation_date', None)}. "
            "This is historical context, not a forecast."
        )
    else:
        st.caption(
            "A 3% illustrative assumption is provided "
            "because a usable CPI reference is unavailable."
        )

    columns = st.columns(3)

    amount = columns[0].number_input(
        "Current annual expenses (USD)",
        min_value=1.0,
        max_value=10000000.0,
        value=33300.0,
        step=1000.0,
        key="market_inflation_annual_cost",
    )

    rate = columns[1].number_input(
        "Assumed annual inflation (%)",
        min_value=-20.0,
        max_value=30.0,
        value=default_rate,
        step=0.25,
        key="market_inflation_assumption",
    )

    years = columns[2].number_input(
        "Projection horizon (years)",
        min_value=1,
        max_value=20,
        value=4,
        step=1,
        key="market_inflation_years",
    )

    result = project_education_cost(
        amount, rate, years
    )

    columns = st.columns(3)

    columns[0].metric(
        "Final-year annual expenses",
        f"${result.final_cost:,.2f}",
    )

    columns[1].metric(
        "Cumulative projected expenses",
        f"${result.cumulative_cost:,.2f}",
    )

    columns[2].metric(
        "Additional cumulative expenses",
        f"${result.cumulative_additional_cost:,.2f}",
    )

    frame = pd.DataFrame([
        {
            "Year": row.year,
            "Projected expenses": row.projected_cost,
            "Zero-inflation baseline": amount,
            "Additional expenses": row.additional_cost,
        }
        for row in result.annual_costs
    ])

    figure = px.line(
        frame,
        x="Year",
        y=[
            "Projected expenses",
            "Zero-inflation baseline",
        ],
        markers=True,
        labels={
            "value": "Annual expenses (USD)",
            "variable": "Scenario",
        },
    )

    figure.update_layout(
        template="plotly_white",
        height=400,
    )

    st.plotly_chart(
        figure,
        width="stretch",
        key="market_inflation_projection_chart",
    )

    st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
    )

    st.download_button(
        "Download education cost projection",
        data=frame.to_csv(index=False),
        file_name="borderwise_education_inflation.csv",
        mime="text/csv",
        key="market_inflation_projection_csv",
    )

    st.caption(
        "Year 0 is the reference cost. Cumulative expenses "
        "include years 1 through the selected horizon. "
        "The model assumes constant annual inflation and "
        "excludes FX changes, financing and discounting."
    )


def render_market_macroeconomics(snapshot):
    st.subheader("US Macroeconomic Conditions")

    indicators = {
        item.series_id: item
        for item in snapshot.indicators
        if item.series_id in MACRO_SERIES
    }

    render_macro_overview(indicators)
    st.divider()

    render_indicator_explorer(indicators)
    st.divider()

    cpi = indicators.get("CPIAUCSL")

    render_inflation_history(cpi)
    st.divider()

    render_cost_projection(cpi)
