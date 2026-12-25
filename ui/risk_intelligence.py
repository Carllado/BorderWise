"""BorderWise V8.4 probabilistic risk dashboard."""

from dataclasses import replace
from time import perf_counter

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ui.advanced_intelligence import (
    render_advanced_risk,
    render_risk_attribution,
    render_customer_lab
)

from engine.monte_carlo import (
    SimulationConfig,
    simulate_risk
)


@st.cache_data(show_spinner=False, max_entries=8)
def cached_simulation(initial_home, initial_usd, events, config):
    start = perf_counter()

    result = simulate_risk(
        initial_home,
        initial_usd,
        events,
        config
    )

    return result, perf_counter() - start


def render_risk_intelligence(
    initial_home,
    initial_usd,
    events,
    currency
):
    st.title("Risk Intelligence")

    st.caption(
        f"{currency} → USD | January–March 2027 | "
        "Monte Carlo financial risk simulation"
    )

    st.write(
        "Explore thousands of possible financial outcomes "
        "before important education payment deadlines."
    )

    st.info(
        "This laboratory uses independent probabilistic "
        "assumptions. The deterministic FX shock, emergency "
        "amount and transfer delay in the sidebar are not "
        "applied to these simulations."
    )

    st.subheader("Simulation assumptions")

    st.caption(
        "Changes to this form take effect only after "
        "pressing Run risk simulation. Results below "
        "reflect the last submitted assumptions."
    )

    with st.form("risk_simulation_parameters"):
        c1, c2, c3 = st.columns(3)

        simulations = c1.selectbox(
            "Number of simulations",
            [1000, 5000, 10000, 25000, 50000],
            index=2
        )

        fx_mean = c2.number_input(
            "Mean FX shock (%)",
            min_value=-30.0,
            max_value=30.0,
            value=0.0,
            step=1.0
        )

        fx_std = c3.number_input(
            "FX standard deviation (%)",
            min_value=0.0,
            max_value=30.0,
            value=5.0,
            step=1.0
        )

        c4, c5, c6 = st.columns(3)

        probability = c4.slider(
            "Emergency probability (%)",
            0, 100, 20
        )

        max_delay = c5.slider(
            "Maximum transfer delay (days)",
            0, 30, 10
        )

        seed = c6.number_input(
            "Random seed",
            min_value=0,
            max_value=1000000,
            value=42,
            step=1
        )

        c7, c8, c9 = st.columns(3)

        emergency_min = c7.number_input(
            "Minimum emergency cost ($)",
            min_value=0.0,
            value=500.0,
            step=100.0
        )

        emergency_mode = c8.number_input(
            "Most likely emergency cost ($)",
            min_value=0.0,
            value=2500.0,
            step=100.0
        )

        emergency_max = c9.number_input(
            "Maximum emergency cost ($)",
            min_value=0.0,
            value=5000.0,
            step=100.0
        )

        reserve = st.number_input(
            "Additional starting USD reserve",
            min_value=0.0,
            value=0.0,
            step=500.0
        )

        submitted = st.form_submit_button(
            "Run risk simulation",
            type="primary"
        )

    if submitted:
        try:
            config = SimulationConfig(
                simulations=int(simulations),
                fx_mean_pct=fx_mean,
                fx_std_pct=fx_std,
                emergency_probability=probability / 100,
                emergency_min=emergency_min,
                emergency_mode=emergency_mode,
                emergency_max=emergency_max,
                max_transfer_delay=max_delay,
                additional_usd=reserve,
                seed=int(seed)
            )

            st.session_state["risk_config"] = config

        except ValueError as error:
            st.error(str(error))
            return

    config = st.session_state.get(
        "risk_config",
        SimulationConfig()
    )

    with st.spinner("Evaluating financial scenarios..."):
        result, elapsed = cached_simulation(
            initial_home,
            initial_usd,
            tuple(events),
            config
        )

    df = pd.DataFrame(result["scenarios"])

    st.caption(
        f"{config.simulations:,} scenarios | "
        f"Seed {config.seed} | "
        f"FX mean {config.fx_mean_pct:.1f}% | "
        f"FX volatility {config.fx_std_pct:.1f}% | "
        f"Emergency probability "
        f"{config.emergency_probability:.0%} | "
        f"Maximum delay {config.max_transfer_delay} days | "
        f"Extra USD ${config.additional_usd:,.0f} | "
        f"Original computation {elapsed:.3f}s"
    )

    st.divider()
    st.subheader("Probabilistic risk assessment")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Liquidity shortage probability",
        f"{result['shortfall_probability']:.2%}"
    )

    c2.metric(
        "Fully funded probability",
        f"{result['fully_funded_probability']:.2%}"
    )

    c3.metric(
        "Transfer failure probability",
        f"{result['transfer_failure_probability']:.2%}"
    )

    c4.metric(
        "P95 remaining liquidity gap",
        f"${result['p95_shortfall']:,.2f}"
    )

    if result["financial_risk_probability"] > 0:
        st.warning(
            f"{result['financial_risk_probability']:.2%} "
            "of modeled scenarios experience a liquidity "
            "shortage, a failed transfer, or both."
        )
    else:
        st.success(
            "No funding gaps or transfer failures were "
            "observed in the simulated scenarios."
        )

    left, right = st.columns(2)

    with left:
        st.subheader("Scenario outcomes")

        outcomes = pd.DataFrame({
            "Outcome": ["At risk", "Fully funded"],
            "Scenarios": [
                int((df["status"] == "AT_RISK").sum()),
                int((df["status"] == "FUNDED").sum())
            ]
        })

        fig = px.pie(
            outcomes,
            names="Outcome",
            values="Scenarios",
            hole=0.6,
            color="Outcome",
            color_discrete_map={
                "At risk": "#DC2626",
                "Fully funded": "#059669"
            }
        )

        fig.update_layout(template="plotly_white")

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with right:
        st.subheader("Funding gap distribution")

        fig = px.histogram(
            df,
            x="maximum_shortfall",
            nbins=40,
            labels={
                "maximum_shortfall": "Maximum USD gap"
            },
            color_discrete_sequence=["#2563EB"]
        )

        fig.add_vline(
            x=result["p95_shortfall"],
            line_dash="dash",
            line_color="#DC2626",
            annotation_text="P95"
        )

        fig.update_layout(
            template="plotly_white",
            yaxis_title="Number of scenarios"
        )

        fig.update_xaxes(tickprefix="$")

        st.plotly_chart(
            fig,
            width="stretch"
        )

    st.subheader("Financial resilience")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "P50 gap",
        f"${result['p50_shortfall']:,.2f}"
    )

    c2.metric(
        "P90 gap",
        f"${result['p90_shortfall']:,.2f}"
    )

    c3.metric(
        "P95 gap",
        f"${result['p95_shortfall']:,.2f}"
    )

    c4.metric(
        "P99 gap",
        f"${result['p99_shortfall']:,.2f}"
    )

    st.write(
        "The P95 gap is the additional starting USD "
        "needed to cover liquidity shortages in at least "
        "95% of these simulated scenarios, beyond any "
        "reserve already included."
    )

    st.caption(
        "A USD reserve does not necessarily resolve "
        "failed home-currency transfers."
    )

    st.subheader("Transfer timing intelligence")

    delay_df = df.assign(
        shortage=df["maximum_shortfall"] > 0
    ).groupby(
        "transfer_delay_days",
        as_index=False
    ).agg(
        shortage_probability=("shortage", "mean"),
        average_gap=("maximum_shortfall", "mean"),
        scenarios=("simulation", "count")
    )

    fig = px.bar(
        delay_df,
        x="transfer_delay_days",
        y="shortage_probability",
        hover_data=["average_gap", "scenarios"],
        labels={
            "transfer_delay_days": "Transfer delay (days)",
            "shortage_probability": "Shortage probability"
        },
        color_discrete_sequence=["#2563EB"]
    )

    fig.update_layout(template="plotly_white")
    fig.update_yaxes(tickformat=".0%", range=[0, 1])

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.subheader("Reserve sensitivity analysis")

    # Adding USD shifts every projected USD balance
    # by the same amount without changing transfers.
    gaps = df["maximum_shortfall"].to_numpy()

    max_reserve = max(
        1000.0,
        float(np.max(gaps))
    )

    extra_reserves = np.linspace(
        0, max_reserve, 101
    )

    sensitivity = pd.DataFrame({
        "additional_reserve": extra_reserves,
        "shortfall_probability": [
            float(np.mean(gaps > value))
            for value in extra_reserves
        ]
    })

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=sensitivity["additional_reserve"],
        y=sensitivity["shortfall_probability"],
        mode="lines",
        name="Liquidity shortage probability",
        line=dict(
            color="#2563EB",
            width=3,
            shape="hv"
        )
    ))

    fig.add_hline(
        y=0.05,
        line_dash="dash",
        line_color="#059669",
        annotation_text="5% modeled risk"
    )

    fig.add_vline(
        x=result["p95_shortfall"],
        line_dash="dash",
        line_color="#D97706",
        annotation_text="P95 reserve"
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Further USD reserve",
        yaxis_title="Liquidity shortage probability"
    )

    fig.update_xaxes(tickprefix="$")
    fig.update_yaxes(tickformat=".0%", range=[0, 1])

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.divider()

    st.header("Advanced Financial Intelligence")

    advanced_tab, attribution_tab, customer_tab = st.tabs([
        "Quantitative Risk",
        "Risk Attribution",
        "Customer Simulation Lab"
    ])

    with advanced_tab:
        render_advanced_risk(result)

    with attribution_tab:
        render_risk_attribution(
            initial_home,
            initial_usd,
            events,
            config
        )

    with customer_tab:
        render_customer_lab()

    st.divider()

    st.subheader("Simulation data")

    st.dataframe(
        df.head(100),
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Download all simulation scenarios (CSV)",
        data=df.to_csv(index=False),
        file_name="borderwise_monte_carlo.csv",
        mime="text/csv"
    )

    with st.expander("Model assumptions and limitations"):
        st.markdown("""
- FX shocks follow a truncated normal distribution.
- Emergency occurrence follows a Bernoulli distribution.
- Emergency severity follows a triangular distribution.
- First-transfer delays follow a discrete uniform distribution.
- Risk factors are modeled independently.
- Emergency timing remains fixed in the demonstration profile.
- Exchange-rate shocks apply across the modeled quarter.
- Probability estimates are conditional on selected assumptions.
- These distributions are illustrative, not calibrated forecasts.
- No live banking or payment processing is performed.
        """)
