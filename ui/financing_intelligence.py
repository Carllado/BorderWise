"""BorderWise V12.4 education financing dashboard."""

from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from engine.loan_math import LoanTerms

from engine.education_financing import (
    RepaymentProfile,
    assess_financing,
    financing_stress_test,
    financing_adjusted_npv,
    size_loan_for_funding
)


REPORT_DIR = (
    Path(__file__).resolve().parents[1]
    / "docs" / "validation" / "v12_3"
)


def money(value):
    return f"${value:,.2f}"


def percentage(value):
    return "N/A" if value is None else f"{value:.2%}"


def render_loan_lab(result):

    loan = result["loan"]

    cols = st.columns(4)

    cols[0].metric(
        "Net funding",
        money(result["net_proceeds"])
    )

    cols[1].metric(
        "Required monthly payment",
        money(result["required_monthly_payment"])
    )

    cols[2].metric(
        "Lifetime financing cost",
        money(result["total_financing_cost"])
    )

    cols[3].metric(
        "Total repayment",
        money(result["total_repayment"])
    )

    schedule = pd.DataFrame(loan["schedule"])

    if schedule.empty:

        st.info("No outstanding education loan.")
        return

    balance_column = next(
        (
            key for key in [
                "ending_balance",
                "closing_balance",
                "balance"
            ]
            if key in schedule.columns
        ),
        None
    )

    if balance_column:

        fig = px.line(
            schedule,
            x="month",
            y=balance_column,
            title="Outstanding loan balance",
            labels={
                "month": "Month",
                balance_column: "Outstanding balance (USD)"
            }
        )

        fig.update_traces(
            line_color="#2563EB",
            line_width=3
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            key="financing_balance"
        )

    st.subheader("Monthly amortization schedule")

    st.dataframe(
        schedule,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download amortization schedule",
        schedule.to_csv(index=False),
        file_name="borderwise_loan_schedule.csv",
        mime="text/csv",
        key="financing_schedule_download"
    )


def render_affordability(result):

    cols = st.columns(3)

    cols[0].metric(
        "Monthly surplus",
        money(result["monthly_surplus"])
    )

    cols[1].metric(
        "Total debt-to-income",
        percentage(result["debt_to_income"])
    )

    cols[2].metric(
        "Maximum modeled net funding",
        money(
            result["maximum_affordable_net_funding"]
        )
    )

    if result["affordable"]:

        st.success(
            "Repayment is within the modeled "
            "affordability constraints."
        )

    else:

        st.error(
            "Repayment exceeds the modeled "
            "affordability constraints."
        )

    if result["funding_sufficient"]:

        st.info(
            "Net proceeds cover the entered "
            "funding requirement."
        )

    else:

        st.warning(
            "Remaining funding gap: "
            + money(result["remaining_funding_gap"])
        )

    capacity = result["capacity"]

    st.subheader("Repayment capacity")

    st.dataframe(
        pd.DataFrame([
            {
                "Indicator": "Monthly gross income",
                "Amount": result["monthly_gross_income"]
            },
            {
                "Indicator": "Monthly take-home income",
                "Amount": result["monthly_net_income"]
            },
            {
                "Indicator": "Cash-flow payment capacity",
                "Amount": capacity["cashflow_capacity"]
            },
            {
                "Indicator": "Debt-ratio payment capacity",
                "Amount": capacity["debt_ratio_capacity"]
            },
            {
                "Indicator": "Maximum modeled payment",
                "Amount": result["maximum_monthly_payment"]
            },
            {
                "Indicator": "Peak loan payment",
                "Amount": result["peak_monthly_payment"]
            }
        ]),
        hide_index=True,
        use_container_width=True,
        column_config={
            "Amount": st.column_config.NumberColumn(
                format="$%.2f"
            )
        }
    )

    st.caption(
        "Binding constraint: "
        + capacity["binding_constraint"]
    )

    st.caption(
        "The debt-to-income threshold is a user-defined "
        "modeling constraint, not a lender approval rule."
    )


def render_financing_stress(gap, terms, profile):

    rows = financing_stress_test(
        gap, terms, profile
    )

    df = pd.DataFrame(rows)

    passed = sum(
        row["affordable"]
        and row["funding_sufficient"]
        for row in rows
    )

    cols = st.columns(3)

    cols[0].metric(
        "Stress conditions passed",
        f"{passed}/{len(rows)}"
    )

    cols[1].metric(
        "Scenario resilience",
        f"{100 * passed / len(rows):.1f}%"
    )

    cols[2].metric(
        "Worst monthly surplus",
        money(df["monthly_surplus"].min())
    )

    fig = px.bar(
        df,
        x="scenario",
        y="monthly_surplus",
        color="affordable",
        color_discrete_map={
            True: "#0D9488",
            False: "#DC2626"
        },
        title="Monthly surplus under economic stress",
        labels={
            "scenario": "Economic scenario",
            "monthly_surplus": "Monthly surplus (USD)",
            "affordable": "Repayment affordable"
        }
    )

    fig.add_hline(y=0)

    st.plotly_chart(
        fig,
        use_container_width=True,
        key="financing_stress_chart"
    )

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download repayment stress results",
        df.to_csv(index=False),
        file_name="borderwise_repayment_stress.csv",
        mime="text/csv",
        key="financing_stress_download"
    )

    st.caption(
        "Scenario resilience is the fraction of specified "
        "stress conditions passed, not the probability "
        "of successful repayment."
    )


def render_customer_financing_lab():

    st.subheader("Synthetic customer financing research")

    st.caption(
        "Precomputed V12.3 research. These six synthetic "
        "profiles are not actual customers or observed "
        "loan performance data."
    )

    required_files = [
        "validation_report.json",
        "customer_financing_matrix.csv",
        "repayment_stress_matrix.csv",
        "financing_selection_summary.csv"
    ]

    if not all(
        (REPORT_DIR / name).exists()
        for name in required_files
    ):

        st.warning(
            "Research datasets unavailable. Run "
            "python demo_customer_financing.py."
        )
        return

    report = json.loads(
        (REPORT_DIR / "validation_report.json").read_text()
    )

    matrix = pd.read_csv(
        REPORT_DIR / "customer_financing_matrix.csv"
    )

    selections = pd.read_csv(
        REPORT_DIR / "financing_selection_summary.csv"
    )

    cols = st.columns(4)

    cols[0].metric(
        "Synthetic customers",
        report["customer_count"]
    )

    cols[1].metric(
        "Financing combinations",
        report["combination_count"]
    )

    cols[2].metric(
        "Stress evaluations",
        report["evaluation_count"]
    )

    cols[3].metric(
        "Fully resilient combinations",
        report["fully_resilient_combinations"]
    )

    st.caption(
        "Zero-principal alternatives repeat equivalent "
        "no-borrowing cases. Counts are experimental "
        "combinations, not independent customers."
    )

    customer_id = st.selectbox(
        "Research customer",
        matrix["customer_id"].unique(),
        index=len(matrix["customer_id"].unique()) - 1,
        key="financing_research_customer"
    )

    customer = matrix[
        matrix["customer_id"] == customer_id
    ]

    income_options = sorted(
        customer["annual_income"].unique()
    )

    income = st.selectbox(
        "Hypothetical annual income",
        income_options,
        index=income_options.index(60000)
        if 60000 in income_options else 0,
        format_func=lambda value: f"${value:,.0f}",
        key="financing_research_income"
    )

    selected = customer[
        customer["annual_income"] == income
    ].copy()

    gap = float(
        selected["structural_gap_lower_bound"].iloc[0]
    )

    st.metric(
        "Minimum structural funding deficit",
        money(gap)
    )

    if gap <= 1e-8:

        st.info(
            "No aggregate structural deficit detected. "
            "This does not rule out timing, currency "
            "or emergency liquidity risks."
        )

    else:

        st.warning(
            "This is an optimistic funding-gap lower "
            "bound, not a complete borrowing requirement."
        )

    fig = px.scatter(
        selected,
        x="peak_monthly_payment",
        y="total_financing_cost",
        color="targets_met",
        hover_name="financing",
        hover_data=["resilience_score"],
        title="Repayment and financing cost trade-off",
        labels={
            "peak_monthly_payment":
                "Peak monthly payment (USD)",
            "total_financing_cost":
                "Lifetime financing cost (USD)",
            "targets_met":
                "Baseline constraints met"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key="financing_research_tradeoff"
    )

    st.dataframe(
        selected[[
            "financing",
            "net_proceeds",
            "peak_monthly_payment",
            "total_financing_cost",
            "monthly_surplus",
            "resilience_score",
            "targets_met"
        ]],
        hide_index=True,
        use_container_width=True
    )

    selection = selections[
        (selections["customer_id"] == customer_id)
        & (selections["annual_income"] == income)
    ]

    if not selection.empty:

        row = selection.iloc[0]

        if pd.isna(row["selected_financing"]):

            st.warning(
                "No feasible alternative found "
                "within the modeled candidate set."
            )

        else:

            st.info(
                "Highest-ranked modeled alternative: "
                + str(row["selected_financing"])
                + ". Ranking prioritizes scenario "
                "resilience, then financing cost."
            )

    with st.expander("Research dataset downloads"):

        for filename in required_files:

            st.download_button(
                filename,
                (REPORT_DIR / filename).read_bytes(),
                file_name=filename,
                mime=(
                    "application/json"
                    if filename.endswith(".json")
                    else "text/csv"
                ),
                key=f"financing_export_{filename}"
            )


def render_financing_intelligence():

    st.title("Education Financing Intelligence")

    st.markdown(
        "Evaluate education loan costs, repayment "
        "affordability and financial resilience."
    )

    st.caption(
        "All loan terms are hypothetical. This is "
        "decision-support modeling, not a loan offer, "
        "eligibility assessment or lending recommendation."
    )

    with st.form("financing_assumptions"):

        st.subheader("Loan assumptions")

        a, b, c = st.columns(3)

        gap = a.number_input(
            "Required net funding (USD)",
            min_value=0.0,
            max_value=500000.0,
            value=30000.0,
            step=500.0
        )

        principal = b.number_input(
            "Gross loan principal (USD)",
            min_value=0.0,
            max_value=1000000.0,
            value=30000.0,
            step=500.0
        )

        fee = c.number_input(
            "Origination fee (%)",
            min_value=0.0,
            max_value=10.0,
            value=2.0,
            step=0.5
        )

        rate = a.number_input(
            "Annual interest rate (%)",
            min_value=0.0,
            max_value=25.0,
            value=6.0,
            step=0.5
        )

        years = b.number_input(
            "Repayment years",
            min_value=1,
            max_value=30,
            value=10
        )

        grace = c.number_input(
            "Grace months",
            min_value=0,
            max_value=60,
            value=0
        )

        mode = a.selectbox(
            "Grace arrangement",
            [
                "capitalized",
                "interest_only",
                "interest_free"
            ]
        )

        extra = b.number_input(
            "Extra monthly payment (USD)",
            min_value=0.0,
            max_value=5000.0,
            value=0.0,
            step=50.0
        )

        auto_size = c.checkbox(
            "Size principal to net funding gap",
            value=False
        )

        st.subheader("Repayment assumptions")

        a, b, c = st.columns(3)

        income = a.number_input(
            "Annual gross income (USD)",
            min_value=0.0,
            max_value=1000000.0,
            value=60000.0,
            step=5000.0
        )

        tax = b.number_input(
            "Effective tax rate (%)",
            min_value=0.0,
            max_value=60.0,
            value=20.0
        )

        living = c.number_input(
            "Monthly living expenses (USD)",
            min_value=0.0,
            value=2500.0,
            step=100.0
        )

        debt = a.number_input(
            "Existing monthly debt (USD)",
            min_value=0.0,
            value=200.0,
            step=50.0
        )

        savings = b.number_input(
            "Monthly savings target (USD)",
            min_value=0.0,
            value=500.0,
            step=50.0
        )

        dti = c.number_input(
            "Maximum total debt-to-income (%)",
            min_value=0.0,
            max_value=100.0,
            value=15.0
        )

        submitted = st.form_submit_button(
            "Evaluate education financing",
            type="primary"
        )

    if (
        submitted
        or "financing_active_assumptions"
        not in st.session_state
    ):

        try:

            terms = LoanTerms(
                principal=principal,
                annual_rate=rate / 100,
                repayment_months=years * 12,
                grace_months=grace,
                grace_mode=mode,
                origination_fee_pct=fee,
                extra_monthly_payment=extra
            )

            if auto_size:

                terms = size_loan_for_funding(
                    gap, terms
                )

            profile = RepaymentProfile(
                annual_gross_income=income,
                effective_tax_rate=tax / 100,
                monthly_living_expenses=living,
                existing_monthly_debt=debt,
                monthly_savings_target=savings,
                maximum_debt_to_income=dti / 100
            )

            result = assess_financing(
                gap, terms, profile
            )

            st.session_state[
                "financing_active_assumptions"
            ] = (gap, terms, profile, result)

        except ValueError as error:

            st.error(str(error))
            return

    gap, terms, profile, result = st.session_state[
        "financing_active_assumptions"
    ]

    st.caption(
        f"Active evaluation: {money(terms.principal)} "
        f"principal at {terms.annual_rate:.2%}, "
        f"{money(profile.annual_gross_income)} "
        "annual income. Submit the form to apply changes."
    )

    tabs = st.tabs([
        "Loan Laboratory",
        "Repayment Affordability",
        "Financing Stress Testing",
        "Customer Financing Research"
    ])

    with tabs[0]:

        render_loan_lab(result)

        with st.expander(
            "Financing-adjusted investment NPV"
        ):

            unlevered = st.number_input(
                "Unlevered education NPV (USD)",
                value=100000.0,
                step=10000.0,
                key="financing_unlevered_npv"
            )

            discount = st.number_input(
                "Annual discount rate (%)",
                min_value=0.0,
                max_value=50.0,
                value=5.0,
                key="financing_npv_discount"
            )

            npv = financing_adjusted_npv(
                unlevered,
                terms,
                annual_discount_rate=discount / 100
            )

            st.metric(
                "Financing-adjusted NPV",
                money(npv["financing_adjusted_npv"])
            )

            st.metric(
                "Financing NPV contribution",
                money(npv["financing_npv"])
            )

            st.caption(
                "The input education NPV must exclude "
                "financing cash flows. Loan proceeds "
                "are assumed to arrive at month zero."
            )

    with tabs[1]:

        render_affordability(result)

    with tabs[2]:

        render_financing_stress(
            gap, terms, profile
        )

    with tabs[3]:

        render_customer_financing_lab()

    st.divider()

    st.caption(
        "Model limitations: constant repayment income "
        "and expenses, fixed interest rates, simplified "
        "taxes, no lender eligibility assessment, and "
        "no integration of loan disbursement dates "
        "with quarterly cash-flow simulations."
    )
