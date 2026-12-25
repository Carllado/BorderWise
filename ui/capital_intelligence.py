"""BorderWise V11.4 capital optimization dashboard."""

from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.capital_allocation import (
    CapitalAllocation,
    CapitalConstraints,
    allocate_capital,
    maximum_affordable_conversion,
    structural_funding_assessment
)

from engine.capital_optimization import (
    generate_allocations,
    optimize_capital
)

from engine.monte_carlo import SimulationConfig


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "docs" / "validation" / "v11_3"


def usd(value):
    return "N/A" if value is None else f"${value:,.2f}"


def pct(value):
    return "N/A" if value is None else f"{value:.2%}"


def home_money(value, currency):
    return f"{currency} {value:,.2f}"


@st.cache_data(show_spinner=False, max_entries=8)
def cached_optimization(
    initial_home,
    initial_usd,
    events,
    exchange_rate,
    constraints,
    config,
    allocations,
    markup,
    fixed_fee,
    risk_target,
    reserve_limit
):
    return optimize_capital(
        initial_home,
        initial_usd,
        events,
        exchange_rate,
        constraints=constraints,
        config=config,
        allocations=allocations,
        markup_pct=markup,
        fixed_fee=fixed_fee,
        risk_target=risk_target,
        reserve_breach_limit=reserve_limit
    )


def render_allocation(
    initial_home,
    initial_usd,
    exchange_rate,
    currency,
    markup,
    fixed_fee
):
    st.subheader("Immediate capital allocation")

    st.caption(
        "Internal conversion moves existing savings into USD. "
        "External funding introduces new, non-repayable capital."
    )

    left, right = st.columns(2)

    with left:
        converted = st.number_input(
            "Convert existing savings (USD)",
            min_value=0.0,
            max_value=10000.0,
            value=0.0,
            step=500.0,
            key="capital_conversion"
        )

        reserve = st.number_input(
            f"Minimum home reserve ({currency})",
            min_value=0.0,
            value=float(3125 * exchange_rate),
            key=f"capital_reserve_{currency}"
        )

    with right:
        external = st.number_input(
            "New external funding (USD)",
            min_value=0.0,
            max_value=5000.0,
            value=0.0,
            step=500.0,
            key="capital_external"
        )

        advance = st.slider(
            "Advance first transfer (days)",
            0, 14, 0,
            key="capital_advance"
        )

    constraints = CapitalConstraints(
        minimum_home_reserve=reserve,
        maximum_external_usd=5000,
        maximum_converted_usd=10000,
        maximum_advance_days=14
    )

    allocation = CapitalAllocation(
        name="Custom allocation",
        converted_usd=converted,
        external_usd=external,
        advance_days=advance
    )

    result = allocate_capital(
        initial_home,
        initial_usd,
        exchange_rate,
        allocation=allocation,
        constraints=constraints,
        markup_pct=markup,
        fixed_fee=fixed_fee
    )

    a, b, c = st.columns(3)

    a.metric(
        "Remaining home savings",
        home_money(result["home_after"], currency)
    )

    b.metric(
        "Accessible USD liquidity",
        usd(result["usd_after"])
    )

    c.metric(
        "Immediate conversion fees",
        usd(result["conversion_fees_usd"])
    )

    a, b, c = st.columns(3)

    a.metric(
        "Reference wealth before",
        usd(result["wealth_before_usd"])
    )

    b.metric(
        "Reference wealth after",
        usd(result["wealth_after_usd"])
    )

    c.metric(
        "Net wealth change",
        usd(result["wealth_change_usd"])
    )

    if result["feasible"]:
        st.success("Immediate allocation constraints satisfied.")
    else:
        st.error("Immediate allocation is not feasible.")

        for violation in result["violations"]:
            st.write(f"- {violation}")

    affordable = maximum_affordable_conversion(
        initial_home,
        exchange_rate,
        minimum_home_reserve=reserve,
        markup_pct=markup,
        fixed_fee=fixed_fee
    )

    st.metric(
        "Maximum affordable immediate conversion",
        usd(min(affordable, 10000))
    )

    st.caption(
        "Immediate feasibility does not guarantee that "
        "future payments or reserve requirements are satisfied. "
        "Transfer advancement affects future scheduling, "
        "not immediate capital balances."
    )

    st.dataframe(
        pd.DataFrame({
            "Capital component": [
                "Existing home savings",
                "Conversion principal",
                "Conversion fees",
                "Remaining home savings"
            ],
            currency: [
                initial_home,
                -result["conversion_principal_home"],
                -result["conversion_fees_home"],
                result["home_after"]
            ]
        }),
        hide_index=True,
        width="stretch"
    )


def render_strategy(row, title):

    st.markdown(f"**{title}**")

    if row is None:
        st.info("No evaluated allocation satisfies this selection.")
        return

    st.write(row["allocation"])

    if not row["simulated"]:
        st.warning("This allocation was not feasible for simulation.")
        return

    a, b, c = st.columns(3)

    a.metric(
        "Financial risk",
        pct(row["financial_risk_probability"])
    )

    b.metric(
        "Reserve breach risk",
        pct(row["reserve_breach_probability"])
    )

    c.metric(
        "CVaR95 funding gap",
        usd(row["cvar95"])
    )

    st.caption(
        f"Internal conversion: {usd(row['converted_usd'])} | "
        f"External funding: {usd(row['external_usd'])} | "
        f"Transfer advancement: {row['advance_days']} days"
    )

    if row["meets_targets"]:
        st.success("Both modeled risk targets satisfied.")
    else:
        st.warning("Both modeled risk targets are not satisfied.")


def render_optimizer(
    initial_home,
    initial_usd,
    events,
    exchange_rate,
    currency,
    markup,
    fixed_fee
):
    st.subheader("Constrained capital optimization")

    st.caption(
        "Compare discrete capital allocations under common "
        "random scenarios and household reserve constraints."
    )

    with st.form("capital_optimizer_form"):

        a, b = st.columns(2)

        with a:
            reserve_usd = st.number_input(
                "Minimum home reserve (USD equivalent)",
                min_value=0.0,
                value=3125.0,
                step=250.0
            )

            maximum_external = st.number_input(
                "Maximum new external funding (USD)",
                min_value=0.0,
                max_value=5000.0,
                value=5000.0,
                step=500.0
            )

            risk_target = st.slider(
                "Maximum financial risk (%)",
                0, 50, 5
            ) / 100

        with b:
            reserve_limit = st.slider(
                "Maximum reserve breach risk (%)",
                0, 50, 5
            ) / 100

            simulations = st.selectbox(
                "Simulations per candidate",
                [1000, 5000],
                index=0
            )

            seed = st.number_input(
                "Random seed",
                min_value=0,
                max_value=2147483647,
                value=42
            )

        st.markdown("**Uncertainty assumptions**")

        a, b, c = st.columns(3)

        fx_std = a.slider(
            "FX volatility (%)",
            0, 20, 5
        )

        emergency_probability = b.slider(
            "Emergency probability (%)",
            0, 100, 20
        ) / 100

        max_delay = c.slider(
            "Maximum random delay (days)",
            0, 30, 10
        )

        grid_mode = st.selectbox(
            "Candidate search",
            ["Quick screening", "Full candidate grid"]
        )

        submitted = st.form_submit_button(
            "Run capital optimization",
            type="primary"
        )

    constraints = CapitalConstraints(
        minimum_home_reserve=reserve_usd * exchange_rate,
        maximum_external_usd=maximum_external,
        maximum_converted_usd=10000,
        maximum_advance_days=14
    )

    config = SimulationConfig(
        simulations=simulations,
        seed=int(seed),
        fx_std_pct=float(fx_std),
        emergency_probability=emergency_probability,
        max_transfer_delay=max_delay
    )

    if grid_mode == "Quick screening":
        conversions = [0, 2500, 5000]
        external = [0, 2500, 5000]
        advances = [0, 7, 14]
    else:
        conversions = [0, 1000, 2500, 5000, 7500, 10000]
        external = [0, 1000, 2500, 5000]
        advances = [0, 3, 7, 14]

    external = sorted(set(
        [v for v in external if v <= maximum_external]
        + [maximum_external]
    ))

    allocations = tuple(generate_allocations(
        conversions,
        external,
        advances
    ))

    signature = (
        initial_home,
        initial_usd,
        tuple(events),
        exchange_rate,
        constraints,
        config,
        allocations,
        markup,
        fixed_fee,
        risk_target,
        reserve_limit
    )

    st.caption(
        f"{len(allocations)} candidate allocations | "
        f"Up to {len(allocations) * simulations:,} "
        "modeled trajectories"
    )

    if submitted:

        with st.spinner("Evaluating capital strategies..."):

            try:
                result = cached_optimization(*signature)
            except ValueError as error:
                st.session_state.pop("capital_result", None)
                st.error(str(error))
                return None

        st.session_state["capital_result"] = {
            "signature": signature,
            "result": result
        }

    saved = st.session_state.get("capital_result")

    if saved is None:
        st.info("Run an optimization to evaluate your scenario.")
        return None

    if saved["signature"] != signature:
        st.warning(
            "Financial inputs or optimization settings changed. "
            "Run the optimizer again to refresh the results."
        )
        return None

    result = saved["result"]

    a, b, c, d = st.columns(4)

    a.metric("Candidates", result["candidate_count"])
    b.metric("Feasible", result["feasible_count"])
    c.metric("Qualifying", result["qualifying_count"])
    d.metric(
        "Trajectories",
        f"{result['reported_trajectories']:,}"
    )

    if result["target_achievable"]:
        st.success(
            "At least one evaluated strategy satisfies "
            "both modeled risk targets."
        )
    else:
        st.warning(
            "No evaluated strategy satisfies both targets. "
            "This does not prove that no possible strategy exists."
        )

    render_strategy(
        result["baseline"],
        "Baseline allocation"
    )

    st.divider()

    render_strategy(
        result["lowest_risk_strategy"],
        "Lowest financial risk allocation"
    )

    st.divider()

    render_strategy(
        result["minimum_funding_strategy"],
        "Minimum external funding allocation meeting both targets"
    )

    st.caption(
        "The minimum is limited to the evaluated candidate grid. "
        "Observed probabilities are conditional model estimates."
    )

    return result


def render_efficient_strategies(result):

    st.subheader("Efficient capital strategies")

    if result is None:
        st.info("Run the constrained optimizer first.")
        return

    rows = [
        r for r in result["results"]
        if r["simulated"]
    ]

    if not rows:
        st.warning("No feasible simulated allocations.")
        return

    frame = pd.DataFrame(rows)

    frame["Financial risk (%)"] = (
        frame["financial_risk_probability"] * 100
    )

    frame["Reserve risk (%)"] = (
        frame["reserve_breach_probability"] * 100
    )

    frame["Meets both targets"] = frame[
        "meets_targets"
    ].map({True: "Yes", False: "No"})

    fig = px.scatter(
        frame,
        x="Financial risk (%)",
        y="Reserve risk (%)",
        color="Meets both targets",
        hover_name="allocation",
        hover_data=[
            "converted_usd",
            "external_usd",
            "advance_days",
            "cvar95"
        ],
        color_discrete_map={
            "Yes": "#0F766E",
            "No": "#64748B"
        }
    )

    fig.add_vline(
        x=result["risk_target"] * 100,
        line_dash="dash"
    )

    fig.add_hline(
        y=result["reserve_breach_limit"] * 100,
        line_dash="dash"
    )

    fig.update_layout(template="plotly_white")

    st.plotly_chart(
        fig,
        width="stretch",
        key="capital_tradeoff_chart"
    )

    frontier = pd.DataFrame(result["pareto_frontier"])

    st.metric("Pareto-efficient allocations", len(frontier))

    columns = [
        "allocation",
        "converted_usd",
        "external_usd",
        "advance_days",
        "financial_risk_probability",
        "reserve_breach_probability",
        "cvar95",
        "mean_total_fees_usd",
        "meets_targets"
    ]

    if not frontier.empty:

        st.dataframe(
            frontier[columns],
            column_config={
                "financial_risk_probability":
                    st.column_config.NumberColumn(
                        "Financial risk (fraction)",
                        format="%.4f"
                    ),
                "reserve_breach_probability":
                    st.column_config.NumberColumn(
                        "Reserve risk (fraction)",
                        format="%.4f"
                    )
            },
            hide_index=True,
            width="stretch"
        )

    st.download_button(
        "Download evaluated capital allocations",
        data=pd.DataFrame(result["results"]).to_csv(index=False),
        file_name="borderwise_capital_allocations.csv",
        mime="text/csv"
    )

    st.caption(
        "Pareto-efficient strategies are non-dominated under "
        "the engine's modeled objectives. They are not necessarily "
        "target-compliant or suitable for a real household."
    )


def render_customer_research():

    st.subheader("Customer Capital Optimization Laboratory")

    report = RESEARCH / "validation_report.json"

    if not report.exists():
        st.warning("Precomputed research report is unavailable.")
        return

    data = json.loads(report.read_text())

    st.caption(
        "Six synthetic customer profiles | "
        f"{data['simulations_per_candidate']:,} simulations "
        f"per candidate | Seed {data['seed']}"
    )

    a, b, c, d = st.columns(4)

    a.metric("Synthetic customers", data["customer_count"])

    b.metric(
        "Research trajectories",
        f"{data['reported_trajectories']:,}"
    )

    c.metric("Candidate allocations", data["candidate_count"])

    d.metric(
        "Customers meeting both targets",
        f"{data['customers_meeting_targets']}/"
        f"{data['customer_count']}"
    )

    a, b = st.columns(2)

    a.metric(
        "Mean baseline financial risk",
        pct(data["equal_weight_baseline_risk"])
    )

    b.metric(
        "Mean lowest modeled financial risk",
        pct(data["equal_weight_lowest_risk"])
    )

    st.caption(
        "Equal-weight synthetic portfolio averages. "
        "Lowest-risk allocations may violate reserve constraints."
    )

    customers = data["customers"]

    summary = pd.DataFrame([{
        "Customer": row["customer_id"],
        "Baseline risk (%)": row["baseline_risk"] * 100,
        "Lowest risk (%)": row["lowest_risk"] * 100
    } for row in customers])

    chart = summary.melt(
        id_vars="Customer",
        var_name="Scenario",
        value_name="Financial risk (%)"
    )

    fig = px.bar(
        chart,
        x="Customer",
        y="Financial risk (%)",
        color="Scenario",
        barmode="group",
        color_discrete_sequence=["#94A3B8", "#2563EB"]
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="capital_customer_comparison"
    )

    selected = st.selectbox(
        "Research customer",
        [row["customer_id"] for row in customers],
        format_func=lambda value: next(
            row["name"] for row in customers
            if row["customer_id"] == value
        ),
        key="capital_research_customer"
    )

    row = next(
        r for r in customers
        if r["customer_id"] == selected
    )

    st.markdown(f"**{row['diagnosis']}**")

    a, b, c = st.columns(3)

    a.metric(
        "Baseline financial risk",
        pct(row["baseline_risk"])
    )

    b.metric(
        "Best internal-only risk",
        pct(row["best_internal_only_risk"])
    )

    c.metric(
        "Minimum qualifying external funding",
        usd(row["minimum_external_usd"])
    )

    render_strategy(
        row["lowest_risk_strategy"],
        "Lowest modeled financial risk"
    )

    render_strategy(
        row["minimum_funding_strategy"],
        "Minimum qualifying funding strategy"
    )

    if row["structural_assessment"]["structural_deficit"]:
        st.error(
            "Structural funding gap lower bound: "
            + usd(row["structural_assessment"][
                "structural_gap_lower_bound"
            ])
        )

    st.divider()

    st.markdown("**Research downloads**")

    for filename in [
        "customer_capital_summary.csv",
        "capital_allocation_matrix.csv",
        "capital_pareto_frontier.csv",
        "validation_report.json"
    ]:
        path = RESEARCH / filename

        if path.exists():
            st.download_button(
                f"Download {filename}",
                data=path.read_bytes(),
                file_name=filename,
                mime=(
                    "application/json"
                    if filename.endswith(".json")
                    else "text/csv"
                ),
                key=f"capital_download_{filename}"
            )

    st.caption(
        "Synthetic research validates modeled behavior, "
        "not actual customer outcomes, market demand or "
        "guaranteed financial performance."
    )


def render_capital_intelligence(
    initial_home,
    initial_usd,
    events,
    exchange_rate,
    currency,
    markup,
    fixed_fee
):

    st.title("Capital Optimization Intelligence")

    st.write(
        "Balance education payments, accessible USD liquidity "
        "and household financial reserves."
    )

    st.caption(
        f"Active profile: {currency} to USD. "
        "Uses sidebar balances, exchange rate and fees. "
        "Deterministic sidebar stress controls are not applied; "
        "the optimizer uses its own uncertainty assumptions."
    )

    structural = structural_funding_assessment(
        initial_home,
        initial_usd,
        events,
        reference_rate=exchange_rate
    )

    if structural["structural_deficit"]:
        st.error(
            "Structural funding deficit under neutral assumptions. "
            "Optimistic funding gap lower bound: "
            + usd(structural["structural_gap_lower_bound"])
        )

    tabs = st.tabs([
        "Capital Allocation Lab",
        "Constrained Optimizer",
        "Efficient Strategies",
        "Customer Research Lab"
    ])

    with tabs[0]:
        render_allocation(
            initial_home,
            initial_usd,
            exchange_rate,
            currency,
            markup,
            fixed_fee
        )

    with tabs[1]:
        result = render_optimizer(
            initial_home,
            initial_usd,
            events,
            exchange_rate,
            currency,
            markup,
            fixed_fee
        )

    with tabs[2]:
        render_efficient_strategies(result)

    with tabs[3]:
        render_customer_research()

    st.divider()

    st.caption(
        "Internal conversion incurs fees and does not create "
        "new wealth. External funding is assumed non-repayable. "
        "Scheduled transfer amounts remain unchanged. "
        "Transfer advancement assumes funds are available "
        "at the earlier date. This is an educational "
        "decision-support prototype."
    )
