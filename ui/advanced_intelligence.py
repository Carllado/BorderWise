"""BorderWise V8.4 advanced financial intelligence UI."""

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.advanced_risk import analyze_simulation
from engine.risk_attribution import analyze_risk_factors
from engine.customer_intelligence import evaluate_portfolio


def usd(value):
    return f"${value:,.2f}"


def pct(value):
    return f"{value:.2%}"


def render_advanced_risk(simulation):

    metrics = analyze_simulation(simulation)

    st.subheader("Advanced quantitative risk")

    st.caption(
        "Understand both the probability and "
        "financial severity of funding shortages."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Expected maximum gap",
        usd(metrics["expected_funding_gap"])
    )

    c2.metric(
        "Average gap when short",
        usd(metrics["conditional_funding_gap"])
    )

    c3.metric(
        "VaR 95%",
        usd(metrics["var95"])
    )

    c4.metric(
        "CVaR 95%",
        usd(metrics["cvar95"])
    )

    st.caption(
        "Expected maximum gap averages each scenario's "
        "largest funding shortage. CVaR measures the "
        "average gap within the worst 5% of outcomes."
    )

    interval = metrics[
        "financial_risk_confidence_interval"
    ]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Combined financial risk",
        pct(metrics["financial_risk_probability"])
    )

    c2.metric(
        "95% sampling interval",
        f"{interval['lower']:.2%} - "
        f"{interval['upper']:.2%}"
    )

    c3.metric(
        "Worst observed gap",
        usd(metrics["worst_funding_gap"])
    )

    st.caption(
        "The confidence interval measures Monte Carlo "
        "sampling uncertainty, not uncertainty about "
        "whether the financial assumptions are realistic."
    )

    left, right = st.columns(2)

    with left:

        st.markdown("**Tail risk analysis**")

        tail = pd.DataFrame({
            "Confidence": ["90%", "95%", "99%"],
            "VaR": [
                metrics["var90"],
                metrics["var95"],
                metrics["var99"]
            ],
            "CVaR": [
                metrics["cvar90"],
                metrics["cvar95"],
                metrics["cvar99"]
            ]
        })

        fig = px.bar(
            tail,
            x="Confidence",
            y=["VaR", "CVaR"],
            barmode="group",
            color_discrete_sequence=[
                "#2563EB", "#D97706"
            ]
        )

        fig.update_layout(
            template="plotly_white",
            yaxis_title="Maximum funding gap (USD)",
            legend_title_text=""
        )

        fig.update_yaxes(tickprefix="$")

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with right:

        st.markdown("**Funding gap severity**")

        severity = pd.DataFrame(
            metrics["severity_distribution"]
        )

        fig = px.bar(
            severity,
            x="probability",
            y="category",
            orientation="h",
            color_discrete_sequence=["#2563EB"]
        )

        fig.update_layout(
            template="plotly_white",
            xaxis_title="Scenario probability",
            yaxis_title=""
        )

        fig.update_xaxes(tickformat=".0%")
        fig.update_yaxes(autorange="reversed")

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with st.expander("Risk overlap and interpretation"):

        overlap = metrics["risk_overlap"]

        st.dataframe(
            pd.DataFrame({
                "Outcome": [
                    "Neither risk",
                    "Liquidity shortage only",
                    "Transfer failure only",
                    "Both risks"
                ],
                "Probability": [
                    pct(overlap["neither"]),
                    pct(overlap["shortfall_only"]),
                    pct(overlap["transfer_failure_only"]),
                    pct(overlap["both"])
                ]
            }),
            hide_index=True,
            width="stretch"
        )

        st.write(
            "Share of aggregate simulated funding gaps "
            "concentrated in the worst 5% of scenarios: "
            f"{metrics['tail_loss_concentration_pct']:.2f}%."
        )

        st.caption(
            "Zero observed losses do not guarantee "
            "zero future financial risk."
        )


def render_attribution(result):

    baseline = result["baseline"]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Baseline combined risk",
        pct(baseline["financial_risk_probability"])
    )

    c2.metric(
        "Residual modeled risk",
        pct(result["residual_risk_probability"])
    )

    c3.metric(
        "Dominant modeled factor",
        result["dominant_factor"] or "None"
    )

    df = pd.DataFrame(result["experiments"])

    fig = px.bar(
        df,
        x="financial_risk_probability",
        y="factor",
        orientation="h",
        color_discrete_sequence=["#2563EB"],
        labels={
            "financial_risk_probability":
                "Remaining combined risk",
            "factor": ""
        }
    )

    fig.update_layout(template="plotly_white")
    fig.update_xaxes(
        tickformat=".0%",
        range=[0, 1]
    )
    fig.update_yaxes(autorange="reversed")

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.dataframe(
        df[[
            "factor",
            "risk_reduction_pp",
            "expected_gap_reduction",
            "cvar95_reduction"
        ]],
        hide_index=True,
        width="stretch",
        column_config={
            "factor": "Controlled experiment",
            "risk_reduction_pp":
                st.column_config.NumberColumn(
                    "Risk reduction (pp)",
                    format="%.2f"
                ),
            "expected_gap_reduction":
                st.column_config.NumberColumn(
                    "Expected gap reduction",
                    format="$%.2f"
                ),
            "cvar95_reduction":
                st.column_config.NumberColumn(
                    "CVaR reduction",
                    format="$%.2f"
                )
        }
    )

    st.caption(
        "Each experiment neutralizes selected risk "
        "factors using paired scenarios. Effects may "
        "interact and must not be added together. "
        "Factor removal is a diagnostic experiment, "
        "not necessarily an achievable intervention."
    )


def render_risk_attribution(
    initial_home,
    initial_usd,
    events,
    config
):

    st.subheader("Risk factor attribution")

    st.write(
        "Identify which modeled uncertainty contributes "
        "most to the current financial vulnerability."
    )

    profile_key = (
        initial_home,
        initial_usd,
        tuple(events),
        config
    )

    if st.button(
        "Analyze financial risk factors",
        key="run_attribution"
    ):

        with st.spinner("Running controlled experiments..."):

            result = analyze_risk_factors(
                initial_home,
                initial_usd,
                events,
                config
            )

        st.session_state["v84_attribution"] = {
            "profile": profile_key,
            "result": result
        }

    previous = st.session_state.get("v84_attribution")

    if previous is None:

        st.info(
            "Run the analysis to compare currency, "
            "emergency and transfer-delay risks."
        )

    elif previous["profile"] != profile_key:

        st.info(
            "Financial assumptions changed. "
            "Run the analysis again."
        )

    else:

        render_attribution(previous["result"])


@st.cache_data(show_spinner=False, max_entries=4)
def cached_customer_portfolio(simulations, seed):

    return evaluate_portfolio(
        simulations=simulations,
        seed=seed
    )


def render_customer_lab():

    st.subheader("Customer Simulation Lab")

    st.info(
        "This laboratory uses six independent synthetic "
        "customer profiles. It does not use your active "
        "sidebar financial profile."
    )

    with st.form("customer_lab_parameters"):

        c1, c2 = st.columns(2)

        simulations = c1.selectbox(
            "Scenarios per customer",
            [1000, 5000, 10000],
            index=2
        )

        seed = c2.number_input(
            "Customer simulation seed",
            min_value=0,
            max_value=1000000,
            value=42,
            step=1
        )

        submitted = st.form_submit_button(
            "Run customer stress tests",
            type="primary"
        )

    if submitted:

        with st.spinner(
            "Evaluating six customer financial profiles..."
        ):

            st.session_state["v84_portfolio"] = (
                cached_customer_portfolio(
                    int(simulations),
                    int(seed)
                )
            )

    portfolio = st.session_state.get("v84_portfolio")

    if portfolio is None:

        st.caption(
            "Run the laboratory to compare six different "
            "financial situations and their interventions."
        )

        return

    st.caption(
        f"{portfolio['customer_count']} synthetic customers | "
        f"{portfolio['simulations_per_customer']:,} "
        f"scenarios per customer | "
        f"Seed {portfolio['seed']}"
    )

    baseline = portfolio["equal_weight_mean_risk"]
    remaining = portfolio["equal_weight_strategy_risk"]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Average baseline risk",
        pct(baseline)
    )

    c2.metric(
        "Average remaining risk",
        pct(remaining)
    )

    c3.metric(
        "Average risk reduction",
        f"{100 * (baseline - remaining):.2f} pp"
    )

    rows = portfolio["customers"]

    comparison = pd.DataFrame([
        {
            "Customer": row["customer_id"],
            "Profile": row["name"],
            "Currency": row["currency"],
            "Baseline": row["risk_probability"],
            "After intervention":
                row["strategy_risk_probability"]
        }
        for row in rows
    ])

    fig = px.bar(
        comparison,
        x="Customer",
        y=["Baseline", "After intervention"],
        barmode="group",
        hover_data=["Profile", "Currency"],
        color_discrete_sequence=[
            "#64748B", "#0D9488"
        ]
    )

    fig.update_layout(
        template="plotly_white",
        yaxis_title="Combined financial risk",
        legend_title_text=""
    )

    fig.update_yaxes(
        tickformat=".0%",
        range=[0, 1.05]
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.caption(
        "Equal-weight synthetic portfolio averages "
        "are not population-level risk estimates."
    )

    st.divider()
    st.markdown("**Individual customer diagnosis**")

    by_id = {
        row["customer_id"]: row
        for row in rows
    }

    selected = st.selectbox(
        "Select a synthetic customer",
        list(by_id),
        format_func=lambda cid: (
            f"{cid} | {by_id[cid]['name']}"
        )
    )

    row = by_id[selected]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Baseline risk",
        pct(row["risk_probability"])
    )

    c2.metric(
        "Remaining risk",
        pct(row["strategy_risk_probability"])
    )

    c3.metric(
        "Expected maximum gap",
        usd(row["expected_funding_gap"])
    )

    c4.metric(
        "CVaR 95%",
        usd(row["cvar95"])
    )

    st.write(
        f"**Risk classification:** {row['risk_class']}"
    )

    st.write(
        f"**Primary diagnosis:** {row['diagnosis']}"
    )

    st.write(
        "**Lowest-risk tested strategy:** "
        f"{row['lowest_risk_strategy']}"
    )

    c1, c2 = st.columns(2)

    c1.metric(
        "Additional USD capital",
        usd(row["strategy_additional_usd"])
    )

    c2.metric(
        "Transfer advancement",
        f"{row['strategy_advance_days']} days"
    )

    if row["structural_assessment"]["structural_deficit"]:

        st.error(
            "Aggregate resources are insufficient "
            "under the optimistic neutral funding assessment. "
            "The current interventions are insufficient. "
            "Additional funding or affordability "
            "alternatives require evaluation."
        )

    elif row["risk_probability"] == 0:

        st.success(
            "No financial risk was observed in this "
            "sample. Additional intervention was not "
            "required by the evaluated model."
        )

    elif row["strategy_risk_probability"] >= 0.20:

        st.warning(
            "Substantial modeled risk remains after "
            "the lowest-risk tested intervention."
        )

    st.caption(
        "Lowest-risk does not mean most affordable "
        "or feasible. Additional USD represents extra "
        "accessible capital, not an automatic conversion "
        "of existing home-currency savings."
    )

    with st.expander("Customer risk attribution"):

        render_attribution(row["attribution"])

    with st.expander("All tested customer strategies"):

        strategies = pd.DataFrame(row["strategies"])

        st.dataframe(
            strategies[[
                "strategy",
                "advance_days",
                "additional_usd",
                "financial_risk_probability",
                "p95_shortfall",
                "risk_reduction_pp"
            ]],
            hide_index=True,
            width="stretch"
        )

    summary = pd.DataFrame([
        {
            key: value
            for key, value in customer.items()
            if key not in ("attribution", "strategies")
        }
        for customer in rows
    ])

    st.download_button(
        "Download customer intelligence report (CSV)",
        data=summary.to_csv(index=False),
        file_name="borderwise_customer_intelligence.csv",
        mime="text/csv"
    )
