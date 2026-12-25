"""BorderWise V5.0 financial decision dashboard."""

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.decision import (
    Strategy,
    compare_strategies,
    pareto_frontier
)

from engine.monte_carlo import SimulationConfig


@st.cache_data(show_spinner=False)
def cached_strategy_comparison(
    initial_home,
    initial_usd,
    events,
    config,
    strategies
):
    return compare_strategies(
        initial_home,
        initial_usd,
        events,
        config,
        strategies
    )


def render_decision_intelligence(
    initial_home,
    initial_usd,
    events
):
    st.title("Decision Intelligence")

    st.caption(
        "Financial intervention analysis | "
        "Monte Carlo strategy comparison"
    )

    st.write(
        "Compare transfer timing and accessible USD "
        "reserves before important financial deadlines."
    )

    st.info(
        "All strategies experience identical simulated "
        "currency shocks, emergency expenses and transfer "
        "delays. Deterministic sidebar stress controls "
        "are not applied independently on this page."
    )

    st.subheader("Strategy assumptions")

    with st.form("decision_assumptions"):

        c1, c2, c3 = st.columns(3)

        simulations = c1.selectbox(
            "Simulations per strategy",
            [1000, 5000, 10000, 20000],
            index=2
        )

        early_a = c2.number_input(
            "Timing A: days earlier",
            min_value=0,
            max_value=90,
            value=3,
            step=1
        )

        early_b = c3.number_input(
            "Timing B: days earlier",
            min_value=0,
            max_value=90,
            value=7,
            step=1
        )

        c4, c5, c6 = st.columns(3)

        reserve_a = c4.number_input(
            "Reserve A (USD)",
            min_value=0.0,
            value=2500.0,
            step=500.0
        )

        reserve_b = c5.number_input(
            "Reserve B (USD)",
            min_value=0.0,
            value=5000.0,
            step=500.0
        )

        seed = c6.number_input(
            "Random seed",
            min_value=0,
            value=42,
            step=1
        )

        st.caption(
            "Combined strategy uses Timing B and Reserve A."
        )

        st.caption(
            "The simulation uses the default V4 risk "
            "distributions: 0% mean FX shock, 5% FX "
            "standard deviation, 20% emergency probability "
            "and up to 10 days of first-transfer delay."
        )

        submitted = st.form_submit_button(
            "Compare financial strategies",
            type="primary"
        )

    profile_key = (
        float(initial_home),
        float(initial_usd),
        tuple(events)
    )

    state_key = "decision_intelligence_result"

    previous = st.session_state.get(state_key)

    if (
        submitted
        or previous is None
        or previous["profile_key"] != profile_key
    ):
        config = SimulationConfig(
            simulations=int(simulations),
            seed=int(seed)
        )

        strategies = (
            Strategy("Baseline"),
            Strategy(
                "Timing A",
                int(early_a)
            ),
            Strategy(
                "Timing B",
                int(early_b)
            ),
            Strategy(
                "Reserve A",
                0,
                float(reserve_a)
            ),
            Strategy(
                "Reserve B",
                0,
                float(reserve_b)
            ),
            Strategy(
                "Combined",
                int(early_b),
                float(reserve_a)
            )
        )

        with st.spinner("Comparing financial strategies..."):
            rows = cached_strategy_comparison(
                initial_home,
                initial_usd,
                tuple(events),
                config,
                strategies
            )

        st.session_state[state_key] = {
            "profile_key": profile_key,
            "rows": rows,
            "simulations": int(simulations),
            "seed": int(seed)
        }

    result = st.session_state[state_key]

    rows = result["rows"]

    st.caption(
        f"{result['simulations']:,} scenarios per strategy | "
        f"Seed {result['seed']} | "
        "Results reflect the last evaluated assumptions."
    )

    baseline = rows[0]

    best = min(
        rows,
        key=lambda row: (
            row["financial_risk_probability"],
            row["additional_usd"],
            row["advance_days"]
        )
    )

    st.divider()

    st.subheader("Financial decision assessment")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Baseline combined risk",
        f"{baseline['financial_risk_probability']:.2%}"
    )

    c2.metric(
        "Lowest modeled risk",
        f"{best['financial_risk_probability']:.2%}"
    )

    c3.metric(
        "Maximum risk reduction",
        f"{best['risk_reduction_pp']:.2f} pp"
    )

    c4.metric(
        "Lowest-risk strategy P95 gap",
        f"${best['p95_shortfall']:,.2f}"
    )

    st.caption(
        f"Lowest-risk evaluated strategy: {best['strategy']}. "
        "This does not necessarily make it the most "
        "affordable or practical strategy."
    )

    df = pd.DataFrame(rows)

    df["combined_risk_pct"] = (
        df["financial_risk_probability"] * 100
    )

    df["shortfall_pct"] = (
        df["shortfall_probability"] * 100
    )

    df["transfer_failure_pct"] = (
        df["transfer_failure_probability"] * 100
    )

    df["funded_pct"] = (
        df["fully_funded_probability"] * 100
    )

    st.subheader("Strategy comparison")

    table = df[[
        "strategy",
        "advance_days",
        "additional_usd",
        "combined_risk_pct",
        "shortfall_pct",
        "transfer_failure_pct",
        "p95_shortfall",
        "risk_reduction_pp"
    ]].copy()

    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "strategy": "Strategy",
            "advance_days": "Days earlier",
            "additional_usd": st.column_config.NumberColumn(
                "Extra USD",
                format="$%.2f"
            ),
            "combined_risk_pct": st.column_config.NumberColumn(
                "Combined risk (%)",
                format="%.2f"
            ),
            "shortfall_pct": st.column_config.NumberColumn(
                "Shortage risk (%)",
                format="%.2f"
            ),
            "transfer_failure_pct":
                st.column_config.NumberColumn(
                    "Transfer failure (%)",
                    format="%.2f"
                ),
            "p95_shortfall": st.column_config.NumberColumn(
                "P95 gap",
                format="$%.2f"
            ),
            "risk_reduction_pp": st.column_config.NumberColumn(
                "Risk reduction (pp)",
                format="%.2f"
            )
        }
    )

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Combined financial risk")

        fig = px.bar(
            df,
            x="combined_risk_pct",
            y="strategy",
            orientation="h",
            text_auto=".2f",
            labels={
                "combined_risk_pct": "Combined risk (%)",
                "strategy": ""
            }
        )

        fig.update_traces(
            marker_color="#2563eb"
        )

        fig.update_yaxes(
            autorange="reversed"
        )

        fig.update_xaxes(
            range=[0, 100]
        )

        fig.update_layout(
            height=380,
            margin=dict(l=10, r=10, t=15, b=10)
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with c2:
        st.subheader("P95 liquidity gap")

        fig = px.bar(
            df,
            x="p95_shortfall",
            y="strategy",
            orientation="h",
            text_auto=",.0f",
            labels={
                "p95_shortfall": "P95 funding gap (USD)",
                "strategy": ""
            }
        )

        fig.update_traces(
            marker_color="#0f766e"
        )

        fig.update_yaxes(
            autorange="reversed"
        )

        fig.update_layout(
            height=380,
            margin=dict(l=10, r=10, t=15, b=10)
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("Financial strategy trade-offs")

    frontier = pareto_frontier(rows)

    frontier_names = {
        row["strategy"] for row in frontier
    }

    df["pareto_status"] = df["strategy"].apply(
        lambda name: (
            "Nondominated"
            if name in frontier_names
            else "Dominated"
        )
    )

    fig = px.scatter(
        df,
        x="additional_usd",
        y="combined_risk_pct",
        color="pareto_status",
        text="strategy",
        hover_data=[
            "advance_days",
            "p95_shortfall",
            "risk_reduction_pp"
        ],
        labels={
            "additional_usd": "Additional USD capital",
            "combined_risk_pct": "Combined financial risk (%)",
            "pareto_status": "Pareto status",
            "advance_days": "Days earlier"
        },
        color_discrete_map={
            "Nondominated": "#2563eb",
            "Dominated": "#94a3b8"
        }
    )

    fig.update_traces(
        marker=dict(size=13),
        textposition="top center"
    )

    fig.update_yaxes(
        range=[0, 110]
    )

    fig.update_layout(
        height=420
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Pareto classification considers three objectives: "
        "combined financial risk, additional USD and "
        "transfer advancement days. The chart displays "
        "two of these dimensions."
    )

    st.subheader("Decision insights")

    timing = [
        row for row in rows
        if row["additional_usd"] == 0
    ]

    timing_best = min(
        timing,
        key=lambda row: (
            row["financial_risk_probability"],
            row["advance_days"]
        )
    )

    if timing_best["risk_reduction_pp"] > 0:
        st.info(
            f"Advancing the first transfer by "
            f"{timing_best['advance_days']} days reduces "
            f"combined modeled risk by "
            f"{timing_best['risk_reduction_pp']:.2f} "
            "percentage points without additional USD."
        )
    else:
        st.info(
            "The evaluated timing-only interventions "
            "do not reduce combined modeled risk "
            "under these assumptions."
        )

    st.write(
        f"**{len(frontier)} of {len(rows)} strategies** "
        "are nondominated across the three selected "
        "optimization objectives."
    )

    st.download_button(
        "Download strategy comparison (CSV)",
        data=df.to_csv(index=False),
        file_name="borderwise_strategy_comparison.csv",
        mime="text/csv"
    )

    with st.expander("Model assumptions and limitations"):
        st.markdown("""
- All strategies use the same random seed and scenario
  generation method.
- Only the first chronological transfer is advanced.
- Home-country funding must already be accessible
  on the revised transfer date.
- Additional USD is extra available capital, not a
  deduction from existing home-currency savings.
- Earlier transfers do not model changes in FX exposure
  duration or the opportunity cost of capital.
- A zero P95 gap does not guarantee zero financial risk.
- Transfer failures and liquidity shortages are
  measured separately.
- Combined risk includes either or both events.
- Model distributions are illustrative and are not
  calibrated financial forecasts.
- This is an educational planning prototype, not
  a banking or financial advisory service.
        """)
