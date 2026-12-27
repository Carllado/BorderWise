"""BorderWise Market Intelligence dashboard."""

from datetime import date

import streamlit as st

from engine.market_intelligence import MarketIntelligence
from engine.market_chart_data import fx_comparison_frame

import plotly.express as px


DEFAULT_START = date(2023, 1, 1)
DEFAULT_END = date(2026, 12, 26)

SOURCE_LABELS = {
    "fresh_cache": "Recently retrieved cache",
    "stale_cache": "Older cached data",
    "network": "Retrieved from FRED",
}


def source_label(source):
    return SOURCE_LABELS.get(
        source, str(source).replace("_", " ").title()
    )


def render_market_intelligence():
    st.title("Market Intelligence")

    st.write(
        "Understand historical currency movements "
        "and the economic forces affecting "
        "your international education."
    )

    st.caption(
        "Source: Federal Reserve Economic Data (FRED). "
        "Historical reference observations are not "
        "live executable exchange rates."
    )

    with st.form("market_intelligence_controls"):
        left, right = st.columns(2)

        start = left.date_input(
            "Historical start",
            value=DEFAULT_START,
            max_value=date.today(),
        )

        end = right.date_input(
            "Historical end",
            value=DEFAULT_END,
            max_value=date.today(),
        )

        amount = st.number_input(
            "Education payment (USD)",
            min_value=1.0,
            max_value=10000000.0,
            value=27000.0,
            step=1000.0,
        )

        submitted = st.form_submit_button(
            "Load Market Intelligence",
            type="primary",
        )

    if submitted:
        if start > end:
            st.error(
                "Start date must not exceed end date."
            )
            return

        try:
            with st.spinner(
                "Preparing market intelligence..."
            ):
                snapshot = (
                    MarketIntelligence().build_snapshot(
                        start.isoformat(),
                        end.isoformat(),
                        usd_amount=amount,
                    )
                )

            st.session_state[
                "market_intelligence_snapshot"
            ] = snapshot

        except Exception:
            st.error(
                "Unable to prepare market intelligence. "
                "Please check data availability and "
                "your FRED configuration."
            )
            return

    snapshot = st.session_state.get(
        "market_intelligence_snapshot"
    )

    if snapshot is None:
        st.info(
            "Select a historical period and load "
            "Market Intelligence to begin."
        )
        return

    st.caption(
        f"Loaded period: {snapshot.start_date} "
        f"to {snapshot.end_date} | "
        f"Education payment: "
        f"${snapshot.usd_amount:,.2f} USD"
    )

    total = len(snapshot.indicators)
    available = snapshot.available_count

    stale = sum(
        item.source == "stale_cache"
        for item in snapshot.indicators
    )

    columns = st.columns(3)

    columns[0].metric(
        "Available indicators",
        f"{available}/{total}",
    )

    columns[1].metric(
        "FX currencies",
        len(snapshot.fx_indicators),
    )

    columns[2].metric(
        "Older cached indicators",
        stale,
    )

    if available == 0:
        st.warning(
            "No economic observations are currently "
            "available. Configure FRED access or load "
            "a previously cached historical period."
        )
        return

    if available < total:
        st.warning(
            "Some economic indicators are unavailable."
        )

    if stale:
        st.warning(
            "Some indicators use older cached data. "
            "Review observation and retrieval dates."
        )

    st.subheader("Currency overview")

    columns = st.columns(4)

    for column, item in zip(
        columns, snapshot.fx_indicators
    ):
        with column:
            if item.available:
                st.metric(
                    f"{item.currency} per USD",
                    f"{item.latest_value:,.2f}",
                )

                st.caption(
                    f"Observation: {item.latest_date}"
                )

                st.caption(source_label(item.source))

            else:
                st.metric(
                    f"{item.currency} per USD",
                    "Unavailable",
                )

    overview, currency, funding, economy, quality = (
        st.tabs([
            "Overview",
            "Currency Intelligence",
            "Funding Exposure",
            "Macroeconomics",
            "Data Quality",
        ])
    )

    with overview:
        st.subheader("Historical currency comparison")

        frame = fx_comparison_frame(snapshot)

        if frame.empty:
            st.info(
                "Comparable currency histories "
                "are unavailable."
            )

        else:
            figure = px.line(
                frame,
                x="date",
                y="index",
                color="currency",
                labels={
                    "date": "Observation date",
                    "index": "Exchange-rate index",
                    "currency": "Currency",
                },
            )

            figure.add_hline(
                y=100,
                line_dash="dash",
                line_color="gray",
            )

            figure.update_layout(
                template="plotly_white",
                height=450,
                legend_title_text="Currency",
            )

            st.plotly_chart(
                figure,
                width="stretch",
            )

            st.caption(
                "Currencies share a common starting "
                "observation indexed to 100. "
                "A rising index indicates a higher "
                "home-currency cost of one USD."
            )

    with currency:
        st.subheader("Currency Intelligence")

        st.info(
            "Historical exchange rates and rolling "
            "volatility charts will be introduced "
            "in V15.2.3."
        )

    with funding:
        st.subheader("Education Funding Exposure")

        for item in snapshot.fx_indicators:
            if item.available:
                cost = (
                    item.latest_value
                    * snapshot.usd_amount
                )

                st.metric(
                    f"{item.currency} funding requirement",
                    f"{cost:,.2f} {item.currency}",
                )

        st.caption(
            "Reference funding requirements exclude "
            "fees and exchange-rate spreads."
        )

    with economy:
        st.subheader("US Macroeconomic Conditions")

        for item in snapshot.indicators:
            if item.currency is not None:
                continue

            if item.available:
                st.metric(
                    item.name,
                    f"{item.latest_value:,.3f}",
                )

                st.caption(
                    f"Observation: {item.latest_date}"
                )

            else:
                st.write(
                    f"{item.name}: Unavailable"
                )

        st.caption(
            "CPI is an index level, not an "
            "inflation percentage. Detailed units "
            "and macroeconomic charts will be "
            "introduced in V15.2.5."
        )

    with quality:
        st.subheader("Data provenance")

        records = []

        for item in snapshot.indicators:
            records.append({
                "Indicator": item.series_id,
                "Available": item.available,
                "Source": source_label(item.source),
                "Latest observation": (
                    str(item.latest_date)
                    if item.available else "Unavailable"
                ),
                "Valid records": item.valid_records,
                "Missing records": item.missing_records,
            })

        st.dataframe(
            records,
            hide_index=True,
            width="stretch",
        )

        st.markdown("**Original data sources**")

        for item in snapshot.indicators:
            st.markdown(
                f"- [{item.name}]"
                f"(https://fred.stlouisfed.org/"
                f"series/{item.series_id})"
            )

    st.divider()

    st.caption(
        "BorderWise provides historical financial "
        "decision-support information. Historical "
        "observations do not predict future outcomes."
    )
