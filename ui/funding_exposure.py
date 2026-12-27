"""Interactive education funding exposure dashboard."""

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.funding_exposure import (
    analyze_funding_exposure,
)


DEFAULT_SAVINGS = {
    "TWD": 1000000.0,
    "JPY": 5000000.0,
    "INR": 3000000.0,
    "KRW": 40000000.0,
}


def render_funding_exposure(snapshot):
    st.subheader("Education Funding Exposure")

    st.write(
        "Translate historical exchange rates into "
        "education funding requirements and evaluate "
        "the purchasing power of available savings."
    )

    available = {
        item.currency: item
        for item in snapshot.fx_indicators
        if item.available and item.history
    }

    if not available:
        st.info(
            "No historical funding observations "
            "are currently available."
        )
        return

    st.markdown("### Reference funding requirements")

    columns = st.columns(len(available))

    for column, item in zip(
        columns, available.values()
    ):
        cost = item.latest_value * snapshot.usd_amount

        column.metric(
            f"{item.currency} funding requirement",
            f"{cost:,.2f} {item.currency}",
        )

    st.caption(
        "Reference requirements use the education "
        "payment selected above and exclude fees."
    )

    st.divider()

    st.markdown("### Household funding calculator")

    currency = st.selectbox(
        "Funding currency",
        options=list(available),
        key="funding_currency",
    )

    indicator = available[currency]

    left, right = st.columns(2)

    amount = left.number_input(
        "Funding payment (USD)",
        min_value=1.0,
        max_value=10000000.0,
        value=float(snapshot.usd_amount),
        step=1000.0,
        key=f"funding_amount_{snapshot.usd_amount}",
    )

    savings = right.number_input(
        f"Available savings ({currency})",
        min_value=0.0,
        max_value=1000000000000.0,
        value=DEFAULT_SAVINGS.get(currency, 1000000.0),
        step=10000.0,
        key=f"funding_savings_{currency}",
    )

    markup = left.number_input(
        "Funding provider markup (%)",
        min_value=0.0,
        max_value=100.0,
        value=0.5,
        step=0.1,
        key="funding_markup",
    )

    fee = right.number_input(
        f"Funding fixed fee ({currency})",
        min_value=0.0,
        max_value=1000000000.0,
        value=500.0 if currency == "TWD" else 0.0,
        step=100.0,
        key=f"funding_fee_{currency}",
    )

    st.caption(
        "These illustrative assumptions are independent "
        "of My Financial Plan and the sidebar laboratories."
    )

    try:
        result = analyze_funding_exposure(
            indicator,
            amount,
            savings,
            markup,
            fee,
        )
    except (ValueError, OverflowError):
        st.error(
            "Unable to calculate funding exposure. "
            "Please review the financial inputs."
        )
        return

    if result is None:
        st.info("Historical funding data is unavailable.")
        return

    def money(value):
        return f"{value:,.2f} {currency}"

    st.caption(
        f"Historical observations: "
        f"{result['initial_date']} to "
        f"{result['latest_date']}"
    )

    columns = st.columns(3)

    columns[0].metric(
        "Latest total funding cost",
        money(result["latest_cost"]),
    )

    columns[1].metric(
        "Historical funding cost change",
        f"{result['change_pct']:+.2f}%",
    )

    columns[2].metric(
        "Estimated transfer fees",
        money(result["total_fees"]),
    )

    columns = st.columns(3)

    columns[0].metric(
        "Initial funding cost",
        money(result["initial_cost"]),
    )

    columns[1].metric(
        "Additional historical funding",
        money(result["additional_cost"]),
    )

    columns[2].metric(
        "Reference cost before fees",
        money(result["base_cost"]),
    )

    st.markdown("### Historical funding requirements")

    history = result["history"]

    figure = px.line(
        history,
        x="date",
        y=["base_cost", "total_cost"],
        labels={
            "date": "Observation date",
            "value": f"Funding cost ({currency})",
            "variable": "Cost basis",
        },
        color_discrete_sequence=[
            "#94A3B8",
            "#2563EB",
        ],
    )

    for trace in figure.data:
        trace.name = {
            "base_cost": "Reference cost",
            "total_cost": "Including transfer fees",
        }.get(trace.name, trace.name)

    figure.add_hline(
        y=savings,
        line_dash="dash",
        line_color="#D97706",
        annotation_text="Available savings",
    )

    figure.update_layout(
        template="plotly_white",
        height=420,
        hovermode="x unified",
        legend_title_text="",
    )

    st.plotly_chart(
        figure,
        width="stretch",
        key="funding_history_chart",
    )

    columns = st.columns(3)

    columns[0].metric(
        "Minimum historical funding cost",
        money(result["minimum_cost"]),
    )

    columns[1].metric(
        "Maximum historical funding cost",
        money(result["maximum_cost"]),
    )

    columns[2].metric(
        "Average historical funding cost",
        money(result["average_cost"]),
    )

    st.markdown("### Funding affordability")

    resilience = result["resilience"]

    columns = st.columns(3)

    columns[0].metric(
        "Remaining savings",
        money(resilience["buffer"]),
    )

    columns[1].metric(
        "Funding coverage",
        f"{resilience['coverage_pct']:.2f}%",
    )

    columns[2].metric(
        "Maximum affordable FX rate",
        (
            f"{result['break_even_rate']:.4f}"
            if result["break_even_rate"] > 0
            else "Unavailable"
        ),
    )

    if resilience["status"] == "FUNDED":
        st.success(
            "Available savings cover this payment "
            "under the selected reference assumptions."
        )
    else:
        st.warning(
            f"Estimated funding shortfall: "
            f"{money(resilience['shortfall'])}."
        )

    if result["break_even_rate"] > 0:
        st.caption(
            f"Maximum affordable exchange rate: "
            f"{result['break_even_rate']:.4f} "
            f"{currency}/USD. "
            f"Relative FX headroom: "
            f"{result['fx_headroom_pct']:+.2f}%."
        )
    else:
        st.caption(
            "Available savings cannot cover a positive "
            "USD payment after the fixed fee."
        )

    st.markdown("### Exchange-rate sensitivity")

    scenarios = pd.DataFrame(result["scenarios"])

    display = scenarios[
        [
            "shock_pct",
            "exchange_rate",
            "total_cost",
            "additional_cost",
            "buffer",
            "status",
        ]
    ].copy()

    display.columns = [
        "FX shock (%)",
        "Exchange rate",
        f"Total cost ({currency})",
        f"Additional cost ({currency})",
        f"Savings balance ({currency})",
        "Status",
    ]

    st.table(display.round(4))

    st.caption(
        "Positive FX shocks increase the home-currency "
        "cost of USD. Scenarios are hypothetical "
        "and are not probability estimates or forecasts."
    )

    st.download_button(
        "Download historical funding costs (CSV)",
        data=history.to_csv(index=False).encode("utf-8"),
        file_name=f"BorderWise_{currency}_funding_history.csv",
        mime="text/csv",
        key="funding_history_csv",
    )

    st.download_button(
        "Download funding sensitivity (CSV)",
        data=scenarios.to_csv(index=False).encode("utf-8"),
        file_name=f"BorderWise_{currency}_funding_sensitivity.csv",
        mime="text/csv",
        key="funding_sensitivity_csv",
    )

    st.caption(
        "Historical reference observations from FRED. "
        "The same hypothetical transfer charges are "
        "applied throughout the historical period. "
        "Actual provider charges and executable rates "
        "may differ."
    )
