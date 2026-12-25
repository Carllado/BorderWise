"""BorderWise V9.4 macroeconomic intelligence dashboard."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.macroeconomics import (
    MacroScenario,
    default_macro_scenarios
)
from engine.macro_stress import compare_macro_risk
from engine.monte_carlo import SimulationConfig


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "docs" / "validation" / "v9_3"


def usd(value):
    return f"${value:,.2f}"


@st.cache_data(show_spinner=False, max_entries=8)
def cached_macro_analysis(
    initial_home, initial_usd, events,
    config, scenarios
):
    return compare_macro_risk(
        initial_home,
        initial_usd,
        events,
        config,
        scenarios
    )


def render_comparison(rows, key):

    df = pd.DataFrame(rows)

    fig = px.bar(
        df,
        x="financial_risk_probability",
        y="scenario",
        orientation="h",
        color="financial_risk_probability",
        color_continuous_scale=[
            "#0F766E", "#F59E0B", "#DC2626"
        ],
        range_color=[0, 1],
        labels={
            "financial_risk_probability":
                "Combined modeled risk",
            "scenario": "Economic environment"
        }
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False
    )

    fig.update_xaxes(
        tickformat=".0%",
        range=[0, 1.05]
    )

    fig.update_yaxes(autorange="reversed")

    st.plotly_chart(
        fig,
        width="stretch",
        key=f"{key}_risk_chart"
    )

    display = df[[
        "scenario",
        "financial_risk_probability",
        "risk_change_pp",
        "expected_funding_gap",
        "var95",
        "cvar95",
        "affected_funding_events"
    ]].copy()

    display["financial_risk_probability"] *= 100

    st.dataframe(
        display,
        hide_index=True,
        width="stretch",
        column_config={
            "scenario": "Economic environment",
            "financial_risk_probability":
                st.column_config.NumberColumn(
                    "Risk (%)", format="%.2f"
                ),
            "risk_change_pp":
                st.column_config.NumberColumn(
                    "Change (pp)", format="%.2f"
                ),
            "expected_funding_gap":
                st.column_config.NumberColumn(
                    "Expected gap", format="$%.2f"
                ),
            "var95":
                st.column_config.NumberColumn(
                    "VaR95", format="$%.2f"
                ),
            "cvar95":
                st.column_config.NumberColumn(
                    "CVaR95", format="$%.2f"
                ),
            "affected_funding_events":
                "Affected funding events"
        }
    )

    st.download_button(
        "Download economic stress report (CSV)",
        data=df.to_csv(index=False),
        file_name=f"borderwise_{key}.csv",
        mime="text/csv",
        key=f"{key}_download"
    )


def render_scenario_lab(
    initial_home, initial_usd, events
):

    st.subheader("Economic Scenario Lab")

    st.caption(
        "Configure a hypothetical economic environment "
        "and compare it with the baseline using "
        "paired random draws."
    )

    with st.form("macro_custom_form"):

        a, b = st.columns(2)

        fx = a.slider(
            "Currency depreciation (%)",
            -30, 50, 20
        )

        inflation = b.slider(
            "Expense inflation (%)",
            0, 50, 15
        )

        funding = a.slider(
            "Future funding reduction (%)",
            0, 95, 40
        )

        delay = b.slider(
            "Banking disruption (days)",
            0, 30, 21
        )

        simulations = a.selectbox(
            "Simulations per environment",
            [1000, 5000, 10000],
            index=2
        )

        seed = b.number_input(
            "Macro simulation seed",
            min_value=0,
            max_value=1000000,
            value=42,
            step=1
        )

        submitted = st.form_submit_button(
            "Run economic scenario",
            type="primary"
        )

    profile = (
        initial_home,
        initial_usd,
        tuple(events)
    )

    if submitted:

        scenario = MacroScenario(
            "CUSTOM",
            "Custom economic stress",
            fx_shock_pct=float(fx),
            expense_shock_pct=float(inflation),
            funding_shock_pct=-float(funding),
            transfer_delay_days=int(delay)
        )

        config = SimulationConfig(
            simulations=int(simulations),
            seed=int(seed)
        )

        try:

            with st.spinner(
                "Evaluating economic conditions..."
            ):

                rows = cached_macro_analysis(
                    *profile,
                    config,
                    (
                        MacroScenario(
                            "BASE", "Baseline"
                        ),
                        scenario
                    )
                )

            st.session_state["macro_custom_result"] = {
                "profile": profile,
                "rows": rows,
                "config": config,
                "scenario": scenario
            }

        except ValueError as error:
            st.error(str(error))
            return

    saved = st.session_state.get(
        "macro_custom_result"
    )

    if saved is None:
        st.info(
            "Run an economic scenario to begin."
        )
        return

    if saved["profile"] != profile:
        st.warning(
            "Financial profile changed. "
            "Run the scenario again."
        )
        return

    base, stressed = saved["rows"]

    scenario = saved["scenario"]
    config = saved["config"]

    st.caption(
        f"Last submitted scenario | "
        f"FX {scenario.fx_shock_pct:+.0f}% | "
        f"Expenses {scenario.expense_shock_pct:+.0f}% | "
        f"Funding {scenario.funding_shock_pct:+.0f}% | "
        f"Delay {scenario.transfer_delay_days} days | "
        f"{config.simulations:,} simulations per "
        f"environment | Seed {config.seed}"
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Baseline risk",
        f"{base['financial_risk_probability']:.2%}"
    )

    b.metric(
        "Stressed risk",
        f"{stressed['financial_risk_probability']:.2%}"
    )

    c.metric(
        "Risk increase",
        f"{stressed['risk_change_pp']:+.2f} pp"
    )

    d.metric(
        "Stressed CVaR95",
        usd(stressed["cvar95"])
    )

    if (
        scenario.funding_shock_pct != 0
        and stressed["affected_funding_events"] == 0
    ):

        st.warning(
            "No designated future funding events "
            "are exposed to this income shock. "
            "Existing savings are not reduced."
        )

    render_comparison(
        saved["rows"],
        "custom_macro"
    )


def render_standard_environments(
    initial_home, initial_usd, events
):

    st.subheader("Economic Stress Comparison")

    st.write(
        "Compare the active financial profile across "
        "nine predefined economic environments."
    )

    profile = (
        initial_home,
        initial_usd,
        tuple(events)
    )

    simulations = st.selectbox(
        "Standard simulations per environment",
        [1000, 5000, 10000],
        index=2
    )

    if st.button(
        "Run nine economic environments",
        key="run_standard_macro",
        type="primary"
    ):

        config = SimulationConfig(
            simulations=int(simulations),
            seed=42
        )

        try:

            with st.spinner(
                "Evaluating nine economic environments..."
            ):

                rows = cached_macro_analysis(
                    *profile,
                    config,
                    tuple(default_macro_scenarios())
                )

            st.session_state["macro_standard_result"] = {
                "profile": profile,
                "rows": rows,
                "config": config
            }

        except ValueError as error:
            st.error(str(error))
            return

    saved = st.session_state.get(
        "macro_standard_result"
    )

    if saved is None:
        return

    if saved["profile"] != profile:
        st.warning(
            "Financial profile changed. "
            "Run the comparison again."
        )
        return

    st.caption(
        f"{saved['config'].simulations:,} simulations "
        "per environment | Seed 42"
    )

    render_comparison(
        saved["rows"],
        "standard_macro"
    )


def render_customer_macro_lab():

    st.subheader("Customer Macro Laboratory")

    st.info(
        "Precomputed V9.3 research experiment. "
        "Six synthetic customers, nine economic "
        "environments and 540,000 reported trajectories. "
        "These results are independent of sidebar inputs."
    )

    path = REPORTS / "customer_macro_matrix.csv"

    if not path.exists():
        st.error(
            "V9.3 validation report is missing."
        )
        return

    df = pd.read_csv(path)

    metric = st.selectbox(
        "Customer heatmap metric",
        [
            "financial_risk_probability",
            "expected_funding_gap",
            "var95",
            "cvar95"
        ],
        format_func=lambda value: {
            "financial_risk_probability":
                "Combined modeled risk (%)",
            "expected_funding_gap":
                "Expected maximum gap (USD)",
            "var95": "VaR95 (USD)",
            "cvar95": "CVaR95 (USD)"
        }[value]
    )

    matrix = df.pivot(
        index="customer_id",
        columns="scenario_id",
        values=metric
    ).sort_index().sort_index(axis=1)

    probability = (
        metric == "financial_risk_probability"
    )

    if probability:
        matrix = matrix * 100

    fig = px.imshow(
        matrix,
        text_auto=".1f" if probability else ".0f",
        aspect="auto",
        color_continuous_scale=[
            "#D1FAE5", "#FDE68A", "#DC2626"
        ],
        zmin=0,
        zmax=100 if probability else None
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Economic environment",
        yaxis_title="Synthetic customer"
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="macro_customer_heatmap"
    )

    customer = st.selectbox(
        "Select customer",
        sorted(df["customer_id"].unique())
    )

    selected = df[
        df["customer_id"] == customer
    ].copy()

    st.markdown(
        f"**{selected.iloc[0]['customer_name']}**"
    )

    selected["financial_risk_probability"] *= 100

    st.dataframe(
        selected[[
            "scenario",
            "financial_risk_probability",
            "expected_funding_gap",
            "var95",
            "cvar95"
        ]],
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Family income shocks have no effect when "
        "a profile contains no designated exposed "
        "future funding events. This does not mean "
        "recessions are financially harmless."
    )

    with st.expander("Economic environment definitions"):

        st.dataframe(
            pd.DataFrame([
                vars(s)
                for s in default_macro_scenarios()
            ]),
            hide_index=True,
            width="stretch"
        )

    with st.expander("Exported research reports"):

        for report in sorted(REPORTS.glob("*")):

            if report.suffix not in (".csv", ".json"):
                continue

            st.download_button(
                report.name,
                data=report.read_bytes(),
                file_name=report.name,
                mime=(
                    "text/csv"
                    if report.suffix == ".csv"
                    else "application/json"
                ),
                key=f"macro_report_{report.name}"
            )

    st.caption(
        "Synthetic experiments demonstrate model "
        "behavior, not population-level risk, "
        "market demand or predictive accuracy."
    )


def render_macro_intelligence(
    initial_home, initial_usd, events, currency
):

    st.title("Macroeconomic Intelligence")

    st.caption(
        f"{currency} to USD | Economic stress testing"
    )

    st.write(
        "Understand how changing economic conditions "
        "can affect international education funding."
    )

    st.info(
        "Economic shocks are hypothetical. "
        "This page uses independent macro assumptions "
        "and default Monte Carlo distributions. "
        "Sidebar deterministic stress controls "
        "are not applied again."
    )

    a, b, c = st.tabs([
        "Economic Scenario Lab",
        "Economic Stress Comparison",
        "Customer Macro Laboratory"
    ])

    with a:
        render_scenario_lab(
            initial_home, initial_usd, events
        )

    with b:
        render_standard_environments(
            initial_home, initial_usd, events
        )

    with c:
        render_customer_macro_lab()

    with st.expander("Model assumptions and limitations"):

        st.markdown("""
- Positive FX shocks increase home currency per USD.
- Economic shocks are scenario assumptions, not forecasts.
- Baseline and stressed simulations use paired random draws.
- Existing savings are not reduced by income shocks.
- Emergency uncertainty follows the existing Monte Carlo model.
- Interest-rate and borrowing costs are not yet modeled here.
- No live macroeconomic or banking data is used.
        """)
