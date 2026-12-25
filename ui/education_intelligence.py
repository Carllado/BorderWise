"""BorderWise V10.4 Education Investment Dashboard."""

from dataclasses import replace

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from engine.education_investment import (
    InvestmentAssumptions,
    default_pathways,
    compare_pathways,
)

from engine.education_sensitivity import (
    investment_thresholds,
    sensitivity_analysis,
    salary_employment_matrix,
    salary_for_target_npv,
)


def usd(value):

    if value is None:
        return "Undefined"

    return f"${value:,.2f}"


def percent(value):

    if value is None:
        return "Undefined"

    return f"{value:.2%}"


def years(value):

    if value is None:
        return "Not recovered / undefined"

    return f"{value:.2f} years"


def style_chart(fig):

    fig.update_layout(
        template="plotly_white",
        font=dict(color="#14243B"),
        margin=dict(l=20, r=20, t=35, b=20),
    )

    return fig


def render_assumptions():

    st.subheader("Education investment assumptions")

    st.caption(
        "All amounts are in USD. Earnings represent "
        "assumed after-tax income. The education model "
        "is independent of quarterly sidebar inputs."
    )

    with st.form("education_assumptions_form"):

        a, b = st.columns(2)

        horizon = a.slider(
            "Evaluation horizon (years)",
            10, 40, 15
        )

        discount = b.slider(
            "Annual discount rate (%)",
            0.0, 20.0, 5.0, 0.5
        )

        alternative = a.number_input(
            "Alternative starting annual earnings",
            min_value=0.0,
            value=20000.0,
            step=1000.0
        )

        alternative_growth = b.slider(
            "Alternative earnings growth (%)",
            0.0, 10.0, 3.0, 0.5
        )

        pathways = []

        for index, pathway in enumerate(
            default_pathways()
        ):

            with st.expander(pathway.name):

                left, right = st.columns(2)

                costs = tuple(
                    left.number_input(
                        f"Year {year + 1} education cost",
                        min_value=0.0,
                        value=float(cost),
                        step=1000.0,
                        key=f"edu_cost_{index}_{year}"
                    )
                    for year, cost in enumerate(
                        pathway.annual_costs
                    )
                )

                scholarship = right.number_input(
                    "Annual scholarship",
                    min_value=0.0,
                    value=0.0,
                    step=1000.0,
                    key=f"edu_scholarship_{index}"
                )

                salary = right.number_input(
                    "Starting annual after-tax earnings",
                    min_value=0.0,
                    value=float(pathway.starting_salary),
                    step=1000.0,
                    key=f"edu_salary_{index}"
                )

                employment = right.slider(
                    "Employment probability (%)",
                    0, 100, 100,
                    key=f"edu_employment_{index}"
                )

                growth = left.slider(
                    "Annual earnings growth (%)",
                    0.0, 15.0, 3.0, 0.5,
                    key=f"edu_growth_{index}"
                )

                inflation = right.slider(
                    "Annual education inflation (%)",
                    0.0, 15.0, 0.0, 0.5,
                    key=f"edu_inflation_{index}"
                )

                student_income = left.number_input(
                    "Annual student earnings",
                    min_value=0.0,
                    value=0.0,
                    step=1000.0,
                    key=f"edu_student_income_{index}"
                )

                delay = right.slider(
                    "Graduation delay (years)",
                    0, 3, 0,
                    key=f"edu_delay_{index}"
                )

                delay_cost = right.number_input(
                    "Annual cost during graduation delay",
                    min_value=0.0,
                    value=float(pathway.annual_costs[-1]),
                    step=1000.0,
                    key=f"edu_delay_cost_{index}"
                )

                pathways.append(
                    replace(
                        pathway,
                        annual_costs=costs,
                        annual_scholarships=(
                            scholarship,
                        ) * len(costs),
                        starting_salary=salary,
                        employment_probability=(
                            employment / 100
                        ),
                        salary_growth=growth / 100,
                        cost_inflation=inflation / 100,
                        student_annual_income=student_income,
                        graduation_delay=int(delay),
                        delay_annual_cost=delay_cost,
                    )
                )

        submitted = st.form_submit_button(
            "Evaluate education investments",
            type="primary"
        )

    if submitted:

        if any(
            scholarship > cost
            for path in pathways
            for scholarship, cost in zip(
                path.annual_scholarships,
                path.annual_costs
            )
        ):

            st.error(
                "Annual scholarships cannot exceed "
                "the entered annual education costs. "
                "Previous valid results are retained."
            )

        else:

            assumptions = InvestmentAssumptions(
                horizon_years=int(horizon),
                discount_rate=discount / 100,
                alternative_salary=alternative,
                alternative_salary_growth=(
                    alternative_growth / 100
                )
            )

            st.session_state["education_config"] = (
                tuple(pathways),
                assumptions
            )

    return st.session_state.get(
        "education_config",
        (
            default_pathways(),
            InvestmentAssumptions()
        )
    )


def render_comparison(pathways, assumptions, results):

    st.subheader("Pathway Comparison")

    best = results[0]

    direct = next(
        row for row in results
        if row["name"] == pathways[0].name
    )

    transfer = next(
        row for row in results
        if row["name"] == pathways[1].name
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Highest modeled NPV",
        usd(best["npv"])
    )

    b.metric(
        "Transfer cost savings vs direct",
        usd(
            direct["net_education_cost"]
            - transfer["net_education_cost"]
        )
    )

    c.metric(
        "Highest-NPV pathway IRR",
        percent(best["irr"])
    )

    d.metric(
        "Discounted payback",
        years(best["discounted_payback_period"])
    )

    st.write(
        f"Highest modeled NPV: **{best['name']}**"
    )

    df = pd.DataFrame([
        {
            key: value
            for key, value in row.items()
            if key != "timeline"
        }
        for row in results
    ])

    fig = px.bar(
        df,
        x="name",
        y="npv",
        color="name",
        color_discrete_map={
            "Direct university": "#64748B",
            "Community college + transfer": "#2563EB",
            "Domestic university": "#0F766E"
        },
        labels={
            "name": "Education pathway",
            "npv": "Net present value (USD)"
        }
    )

    fig.add_hline(y=0, line_dash="dash")
    fig.update_layout(showlegend=False)

    st.plotly_chart(
        style_chart(fig),
        width="stretch",
        key="edu_comparison_chart"
    )

    display = pd.DataFrame([
        {
            "Pathway": row["name"],
            "Education years": row["duration"],
            "Net education cost": usd(
                row["net_education_cost"]
            ),
            "NPV": usd(row["npv"]),
            "IRR": percent(row["irr"]),
            "ROI": percent(row["roi"]),
            "Payback": years(row["payback_period"]),
            "Discounted payback": years(
                row["discounted_payback_period"]
            ),
            "NPV vs direct": usd(
                row["npv_difference_vs_first"]
            )
        }
        for row in results
    ])

    st.dataframe(
        display,
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Download pathway comparison (CSV)",
        df.to_csv(index=False),
        "borderwise_education_comparison.csv",
        "text/csv",
        key="edu_comparison_download"
    )

    st.caption(
        "Ranking is based only on modeled NPV. "
        "It does not measure admission probability, "
        "academic quality, immigration eligibility "
        "or personal preferences."
    )


def render_projection(results):

    st.subheader("Investment Projection")

    names = [row["name"] for row in results]

    selected = st.selectbox(
        "Projection pathway",
        names,
        key="edu_projection_pathway"
    )

    row = next(
        row for row in results
        if row["name"] == selected
    )

    df = pd.DataFrame(row["timeline"])

    df["cumulative_incremental"] = (
        df["incremental_cashflow"].cumsum()
    )

    df["cumulative_discounted"] = (
        df["discounted_incremental_cashflow"].cumsum()
    )

    a, b, c = st.columns(3)

    a.metric(
        "Net education cost",
        usd(row["net_education_cost"])
    )

    b.metric(
        "Expected career earnings",
        usd(row["expected_career_income"])
    )

    c.metric(
        "Alternative career earnings",
        usd(row["alternative_income"])
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=df["year"],
        y=df["cumulative_incremental"],
        name="Nominal cumulative cash flow",
        line=dict(color="#64748B", width=2)
    ))

    fig.add_trace(go.Scatter(
        x=df["year"],
        y=df["cumulative_discounted"],
        name="Discounted cumulative cash flow",
        line=dict(color="#2563EB", width=3)
    ))

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="#DC2626"
    )

    fig.update_xaxes(title="Years from enrollment")
    fig.update_yaxes(title="Incremental value (USD)")

    st.plotly_chart(
        style_chart(fig),
        width="stretch",
        key="edu_projection_chart"
    )

    a, b = st.columns(2)

    a.metric(
        "Nominal payback",
        years(row["payback_period"])
    )

    b.metric(
        "Discounted payback",
        years(row["discounted_payback_period"])
    )

    st.dataframe(
        df.round(2),
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Download investment projection (CSV)",
        df.to_csv(index=False),
        "borderwise_education_projection.csv",
        "text/csv",
        key="edu_projection_download"
    )


def render_thresholds(pathways, assumptions, results):

    st.subheader("Financial Thresholds")

    selected = st.selectbox(
        "Threshold pathway",
        [path.name for path in pathways],
        index=1,
        key="edu_threshold_pathway"
    )

    pathway = next(
        path for path in pathways
        if path.name == selected
    )

    thresholds = investment_thresholds(
        pathway, assumptions
    )

    a, b, c = st.columns(3)

    a.metric(
        "Break-even annual earnings",
        usd(thresholds["break_even_salary"])
    )

    b.metric(
        "Break-even employment",
        percent(
            thresholds["break_even_employment"]
        )
    )

    c.metric(
        "Starting earnings margin",
        usd(thresholds["salary_margin"])
    )

    a, b = st.columns(2)

    a.metric(
        "Economic education cost ceiling",
        usd(
            thresholds[
                "maximum_modeled_education_cost"
            ]
        )
    )

    b.metric(
        "Additional annual scholarship",
        usd(
            thresholds[
                "additional_annual_scholarship_required"
            ]
        )
    )

    st.caption(
        "These thresholds solve for nonnegative NPV "
        "while holding other assumptions constant. "
        "An undefined threshold may indicate that "
        "the target cannot be achieved."
    )

    direct = next(
        row for row in results
        if row["name"] == pathways[0].name
    )

    target = salary_for_target_npv(
        pathways[1],
        direct["npv"],
        assumptions
    )

    st.subheader("Competitive pathway threshold")

    st.metric(
        "Transfer earnings to match direct NPV",
        usd(target)
    )

    st.warning(
        "The economic education cost ceiling is "
        "not a household budget, borrowing limit "
        "or affordability recommendation. "
        "Scholarship thresholds do not establish "
        "award availability or eligibility."
    )

    st.download_button(
        "Download financial thresholds (CSV)",
        pd.DataFrame([thresholds]).to_csv(index=False),
        "borderwise_education_thresholds.csv",
        "text/csv",
        key="edu_threshold_download"
    )


def render_sensitivity(pathways, assumptions):

    st.subheader("Sensitivity Laboratory")

    selected = st.selectbox(
        "Sensitivity pathway",
        [path.name for path in pathways],
        index=1,
        key="edu_sensitivity_pathway"
    )

    pathway = next(
        path for path in pathways
        if path.name == selected
    )

    df = pd.DataFrame(
        sensitivity_analysis(pathway, assumptions)
    ).sort_values("npv_change")

    fig = px.bar(
        df,
        x="npv_change",
        y="scenario",
        orientation="h",
        color=df["npv_change"] >= 0,
        color_discrete_map={
            True: "#0F766E",
            False: "#DC2626"
        },
        labels={
            "npv_change": "NPV change (USD)",
            "scenario": "Stress experiment"
        }
    )

    fig.update_layout(showlegend=False)

    st.plotly_chart(
        style_chart(fig),
        width="stretch",
        key="edu_sensitivity_chart"
    )

    st.dataframe(
        df.round(2),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Each experiment changes one assumption "
        "while holding the others constant."
    )

    st.subheader("Salary and employment stress matrix")

    a, b = st.columns(2)

    minimum = a.number_input(
        "Minimum matrix annual earnings",
        min_value=0,
        value=40000,
        step=5000,
        key="edu_matrix_min"
    )

    maximum = b.number_input(
        "Maximum matrix annual earnings",
        min_value=0,
        value=100000,
        step=5000,
        key="edu_matrix_max"
    )

    if maximum <= minimum:

        st.warning(
            "Maximum earnings must exceed minimum."
        )

        return

    salaries = [
        minimum + (maximum - minimum) * i / 6
        for i in range(7)
    ]

    probabilities = [
        0.5, 0.6, 0.7, 0.8, 0.9, 1.0
    ]

    matrix_df = pd.DataFrame(
        salary_employment_matrix(
            pathway,
            salaries,
            probabilities,
            assumptions
        )
    )

    matrix = matrix_df.pivot(
        index="starting_salary",
        columns="employment_probability",
        values="npv"
    )

    matrix.index = [
        f"${value:,.0f}"
        for value in matrix.index
    ]

    matrix.columns = [
        f"{value:.0%}"
        for value in matrix.columns
    ]

    fig = px.imshow(
        matrix,
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale=[
            "#B91C1C", "#F8FAFC", "#0F766E"
        ],
        color_continuous_midpoint=0,
        labels=dict(
            x="Employment probability",
            y="Starting annual earnings",
            color="NPV (USD)"
        )
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch",
        key="edu_salary_employment_heatmap"
    )

    positive = int(
        matrix_df["nonnegative_npv"].sum()
    )

    a, b, c = st.columns(3)

    a.metric("Scenario combinations", len(matrix_df))
    b.metric("Nonnegative NPV scenarios", positive)
    c.metric(
        "Negative NPV scenarios",
        len(matrix_df) - positive
    )

    st.caption(
        "These are unweighted hypothetical combinations. "
        "Their proportions are not probabilities "
        "of investment success."
    )

    st.download_button(
        "Download sensitivity experiments (CSV)",
        df.to_csv(index=False),
        "borderwise_education_sensitivity.csv",
        "text/csv",
        key="edu_sensitivity_download"
    )

    st.download_button(
        "Download salary-employment matrix (CSV)",
        matrix_df.to_csv(index=False),
        "borderwise_education_matrix.csv",
        "text/csv",
        key="edu_matrix_download"
    )


def render_education_intelligence():

    st.title("Education Investment Intelligence")

    st.write(
        "Compare education pathways as long-term "
        "financial decisions, incorporating costs, "
        "opportunity costs and uncertain career earnings."
    )

    st.info(
        "All default tuition, scholarship and earnings "
        "assumptions are synthetic. This module does "
        "not predict employment, salary or admission."
    )

    pathways, assumptions = render_assumptions()

    results = compare_pathways(
        pathways, assumptions
    )

    st.caption(
        f"Active evaluated assumptions | "
        f"{assumptions.horizon_years}-year horizon | "
        f"{assumptions.discount_rate:.2%} discount rate | "
        f"{usd(assumptions.alternative_salary)} "
        "alternative starting earnings"
    )

    a, b, c, d = st.tabs([
        "Pathway Comparison",
        "Investment Projection",
        "Financial Thresholds",
        "Sensitivity Laboratory"
    ])

    with a:
        render_comparison(
            pathways, assumptions, results
        )

    with b:
        render_projection(results)

    with c:
        render_thresholds(
            pathways, assumptions, results
        )

    with d:
        render_sensitivity(
            pathways, assumptions
        )

    with st.expander("Model assumptions and limitations"):

        st.markdown("""
- All financial values are modeled in USD.
- Education costs occur at the beginning of each year.
- Income is modeled at year-end.
- Alternative earnings represent opportunity costs.
- Employment probability scales expected career earnings.
- This is an expected-value model, not a stochastic
  career simulation.
- NPV discounts incremental cash flows against
  the alternative career.
- IRR and payback may be undefined for unconventional
  cash-flow patterns.
- Financing costs, borrowing eligibility and household
  liquidity are evaluated separately.
- No verified salary, tuition or employment data is used.
- Financial metrics do not capture all educational benefits.
        """)
