"""BorderWise V13.4 unified customer experience."""

from dataclasses import replace
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from data.financial_profiles import demo_financial_profiles
from engine.cashflow import CashEvent
from engine.financial_profile import (
    CustomerProfile,
    SUPPORTED_CURRENCIES,
    profile_overview,
)
from engine.personalized_assessment import assess_customer
from engine.financial_report import (
    render_financial_report,
    export_assessment_json,
    export_cashflow_csv,
)


PREFIX = "bw_customer_"


def money(value):
    return f"${value:,.2f}"


def reset_customer_session():
    for key in list(st.session_state):
        if key.startswith(PREFIX):
            del st.session_state[key]


def event_dataframe(profile):
    return pd.DataFrame(
        [
            {
                "Date": date.fromisoformat(event.date),
                "Event": event.name,
                "Type": event.kind,
                "Amount": float(event.amount),
            }
            for event in profile.events
        ],
        columns=["Date", "Event", "Type", "Amount"],
    )


def parse_events(frame, rate, markup, fee):
    events = []

    for _, row in frame.iterrows():
        if any(
            pd.isna(row[column])
            for column in ["Date", "Event", "Type", "Amount"]
        ):
            raise ValueError(
                "Every schedule row must be completed."
            )

        kind = str(row["Type"])
        name = str(row["Event"]).strip()

        if not name:
            raise ValueError("Event names cannot be empty.")

        kwargs = {}

        if kind == "transfer":
            kwargs = {
                "exchange_rate": rate,
                "markup_pct": markup,
                "fixed_fee": fee,
            }

        events.append(
            CashEvent(
                date=pd.Timestamp(row["Date"]).date().isoformat(),
                name=name,
                kind=kind,
                amount=float(row["Amount"]),
                **kwargs,
            )
        )

    return tuple(events)


def render_assessment(profile, assessment):
    overview = assessment["overview"]
    risk = assessment["risk"]
    capital = assessment["capital"]

    from ui.financial_readiness import render_financial_readiness

    render_financial_readiness(assessment)

    st.subheader("Your financial position")

    a, b, c, d = st.columns(4)

    a.metric(
        "Aggregate resources",
        money(overview["aggregate_resources_usd"]),
    )

    b.metric(
        "Base obligations",
        money(overview["base_expenses_usd"]),
    )

    c.metric(
        "Structural funding gap",
        money(overview["structural_gap_usd"]),
    )

    d.metric(
        "Modeled financial risk",
        f"{risk['financial_risk_probability']:.2%}",
    )

    st.caption(
        "Aggregate resources are valued before transfer "
        "costs. Simulated frequencies are not forecasts."
    )

    classification = assessment["risk_class"]

    if classification in ("HIGH", "CRITICAL"):
        st.warning(
            f"Modeled risk classification: {classification}"
        )
    else:
        st.info(
            f"Modeled risk classification: {classification}"
        )

    a, b, c = st.columns(3)

    a.metric(
        "Maximum scheduled funding gap",
        money(overview["maximum_shortfall_usd"]),
    )

    b.metric(
        "First projected shortfall",
        overview["first_shortfall_date"] or "None",
    )

    c.metric(
        "Failed scheduled transfers",
        overview["failed_transfers"],
    )

    st.subheader("Projected USD liquidity")

    opening = {
        "date": profile.start_date,
        "name": "Opening balance",
        "usd_balance": profile.initial_usd,
    }

    frame = pd.DataFrame(
        [opening] + overview["cashflow"]["timeline"]
    )

    fig = px.line(
        frame,
        x="date",
        y="usd_balance",
        markers=True,
        hover_name="name",
        labels={
            "date": "Payment date",
            "usd_balance": "Projected USD balance",
        },
    )

    fig.update_traces(
        line=dict(color="#2563EB", width=3)
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="#DC2626",
    )

    fig.update_layout(template="plotly_white")

    st.plotly_chart(
        fig,
        width="stretch",
        key=PREFIX + "liquidity_chart",
    )

    st.caption(
        "Negative projected balances represent unmet "
        "obligations, not authorized bank overdrafts."
    )

    st.subheader("Financial uncertainty")

    a, b, c = st.columns(3)

    a.metric(
        "Expected funding gap",
        money(risk["expected_funding_gap"]),
    )

    b.metric(
        "95% funding-gap VaR",
        money(risk["var95"]),
    )

    c.metric(
        "95% funding-gap CVaR",
        money(risk["cvar95"]),
    )

    st.write(
        "Dominant modeled uncertainty factor: "
        + str(
            assessment["attribution"]["dominant_factor"]
            or "None identified"
        )
    )

    st.subheader("Capital strategy evaluation")

    if capital["target_achievable"]:
        st.success(
            "At least one evaluated strategy satisfies "
            "both modeled risk and reserve targets."
        )
    else:
        st.warning(
            "No evaluated strategy satisfies both "
            "modeled risk and reserve targets."
        )

    strategies = [
        ("Baseline", capital["baseline"]),
        ("Lowest evaluated risk", capital["lowest_risk_strategy"]),
    ]

    if capital["minimum_funding_strategy"] is not None:
        strategies.append(
            (
                "Target-compliant alternative",
                capital["minimum_funding_strategy"],
            )
        )

    rows = []

    for label, strategy in strategies:
        rows.append({
            "Strategy": label,
            "Convert existing savings": money(
                strategy["converted_usd"]
            ),
            "External USD": money(strategy["external_usd"]),
            "Advance days": strategy["advance_days"],
            "Financial risk": (
                f"{strategy['financial_risk_probability']:.2%}"
            ),
            "Reserve breach": (
                f"{strategy['reserve_breach_probability']:.2%}"
            ),
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "Lowest-risk candidates may violate household "
        "reserve constraints. Only target-compliant "
        "alternatives satisfy both modeled limits."
    )

    st.subheader("Your household action plan")

    for action in assessment["action_plan"]:
        with st.container(border=True):
            st.caption(action["priority"])
            st.write(action["title"])
            st.write(action["description"])

            if "amount_usd" in action:
                st.write(
                    "Modeled amount: "
                    + money(action["amount_usd"])
                )

            if action.get("date"):
                st.write(
                    "First shortfall: " + action["date"]
                )

    with st.expander("Methodology and limitations"):
        for limitation in assessment["limitations"]:
            st.write("- " + limitation)


def render_customer_experience():

    st.title("My Financial Plan")

    st.write(
        "Understand your education funding, prepare for "
        "uncertainty and explore your financial options."
    )

    mode = st.radio(
        "How would you like to get started?",
        [
            "Explore an example",
            "Customize my financial plan",
        ],
        horizontal=True,
        key=PREFIX + "onboarding_mode",
    )

    if mode == "Explore an example":
        st.info(
            "Choose one of six fictional households below. "
            "Review its payment schedule, then open Financial "
            "Assessment to evaluate its funding readiness."
        )
    else:
        st.info(
            "Choose a starting profile and replace its example "
            "values with your own anonymized assumptions. "
            "Review all amounts, dates and risk settings."
        )

    a, b, c = st.columns(3)

    with a:
        with st.container(border=True):
            st.markdown("**01 | Build your plan**")
            st.caption("Household resources and payment schedule")

    with b:
        with st.container(border=True):
            st.markdown("**02 | Assess your risk**")
            st.caption("Funding readiness and financial uncertainty")

    with c:
        with st.container(border=True):
            st.markdown("**03 | Explore solutions**")
            st.caption("Funding alternatives and personalized report")

    with st.expander("Your financial plan in three steps"):
        st.markdown(
            """
            **1. Tell us about your household.**
            Choose a synthetic household example or enter
            anonymized financial information.

            **2. Understand your funding readiness.**
            Review education costs, resources and payment timing.

            **3. Explore your alternatives.**
            Compare funding strategies and financial risks.

            Explore **Market Intelligence** for historical
            exchange rates and economic conditions.
            Market observations do not automatically
            change your financial plan.
            """
        )

    st.caption(
        "Use fictional or anonymized information. "
        "No bank credentials are required. "
        "This plan is separate from the advanced laboratories."
    )

    st.button(
        "Reset financial plan",
        key="customer_reset_button",
        on_click=reset_customer_session,
    )

    demos = demo_financial_profiles()

    selected = st.selectbox(
        "Choose a starting profile",
        list(demos),
        format_func=lambda key: (
            f"{key} | {demos[key].name}"
        ),
        key=PREFIX + "selected",
    )

    base = demos[selected]
    key = PREFIX + selected + "_"

    profile_tab, schedule_tab, assessment_tab, report_tab = (
        st.tabs([
            "1. Financial Profile",
            "2. Payment Schedule",
            "3. Financial Assessment",
            "4. Personalized Report",
        ])
    )

    with profile_tab:

        st.subheader("Household financial assumptions")

        name = st.text_input(
            "Plan name",
            value=base.name,
            key=key + "name",
        )

        institution = st.text_input(
            "Institution (optional)",
            value=base.institution,
            key=key + "institution",
        )

        a, b = st.columns(2)

        with a:
            currency = st.selectbox(
                "Plan home currency",
                SUPPORTED_CURRENCIES,
                index=SUPPORTED_CURRENCIES.index(
                    base.currency
                ),
                key=key + "currency",
            )

            initial_home = st.number_input(
                "Home savings",
                min_value=0.0,
                value=float(base.initial_home),
                key=key + "home",
            )

            initial_usd = st.number_input(
                "Accessible USD savings",
                min_value=0.0,
                value=float(base.initial_usd),
                key=key + "usd",
            )

            reserve = st.number_input(
                "Minimum home-currency reserve",
                min_value=0.0,
                value=float(base.minimum_home_reserve),
                key=key + "reserve",
            )

        with b:
            rate = st.number_input(
                "Home currency per USD",
                min_value=0.0001,
                value=float(base.exchange_rate),
                format="%.4f",
                key=key + "rate",
                disabled=currency == "USD",
            )

            markup = st.number_input(
                "Provider markup (%)",
                min_value=0.0,
                value=float(base.markup_pct),
                key=key + "markup",
            )

            fee = st.number_input(
                "Fixed transfer fee in home currency",
                min_value=0.0,
                value=float(base.fixed_fee),
                key=key + "fee",
            )

            external = st.number_input(
                "Maximum additional external USD",
                min_value=0.0,
                value=float(base.maximum_external_usd),
                key=key + "external",
            )

        if currency == "USD":
            rate = 1.0

        if currency != base.currency:
            st.warning(
                "Currency changed. Review all home-currency "
                "amounts, transfer fees and exchange rates. "
                "Existing amounts are not automatically converted."
            )

        start = st.date_input(
            "Planning start date",
            value=date.fromisoformat(base.start_date),
            key=key + "start",
        )

        end = st.date_input(
            "Planning end date",
            value=date.fromisoformat(base.end_date),
            key=key + "end",
        )

        with st.expander("Advanced risk assumptions"):

            fx_std = st.number_input(
                "FX shock standard deviation (%)",
                min_value=0.0,
                max_value=50.0,
                value=float(base.risk_config.fx_std_pct),
                key=key + "fx_std",
                disabled=currency == "USD",
            )

            probability = st.slider(
                "Emergency probability (%)",
                0, 100,
                int(
                    base.risk_config.emergency_probability * 100
                ),
                key=key + "emergency_probability",
            )

            delay = st.slider(
                "Maximum transfer delay (days)",
                0, 90,
                int(base.risk_config.max_transfer_delay),
                key=key + "delay",
            )

            simulations = st.selectbox(
                "Simulations per candidate",
                [1000, 5000, 10000],
                key=key + "simulations",
            )

            seed = st.number_input(
                "Simulation seed",
                min_value=0,
                value=42,
                step=1,
                key=key + "seed",
            )

            st.caption(
                "Emergency severity uses the selected "
                "demonstration profile's assumptions."
            )

    with schedule_tab:

        st.subheader("Your payment and transfer schedule")

        st.caption(
            "Expenses, transfers and USD income use USD. "
            "Home income uses your home currency. "
            "For emergency simulation, retain exactly one "
            "expense named Emergency expense."
        )

        edited = st.data_editor(
            event_dataframe(base),
            num_rows="dynamic",
            hide_index=True,
            width="stretch",
            key=key + "schedule",
            column_config={
                "Date": st.column_config.DateColumn(
                    "Date",
                    required=True,
                    format="YYYY-MM-DD",
                ),
                "Event": st.column_config.TextColumn(
                    "Event",
                    required=True,
                ),
                "Type": st.column_config.SelectboxColumn(
                    "Type",
                    options=[
                        "expense",
                        "transfer",
                        "usd_income",
                        "home_income",
                    ],
                    required=True,
                ),
                "Amount": st.column_config.NumberColumn(
                    "Amount",
                    min_value=0.0,
                    format="%.2f",
                    required=True,
                ),
            },
        )

    profile = None
    validation_error = None

    try:
        config = replace(
            base.risk_config,
            simulations=int(simulations),
            seed=int(seed),
            fx_mean_pct=(
                0.0 if currency == "USD"
                else base.risk_config.fx_mean_pct
            ),
            fx_std_pct=(
                0.0 if currency == "USD" else fx_std
            ),
            emergency_probability=probability / 100,
            max_transfer_delay=int(delay),
        )

        profile = CustomerProfile(
            name=name,
            institution=institution,
            pathway=base.pathway,
            currency=currency,
            exchange_rate=rate,
            initial_home=initial_home,
            initial_usd=initial_usd,
            markup_pct=markup,
            fixed_fee=fee,
            start_date=start.isoformat(),
            end_date=end.isoformat(),
            minimum_home_reserve=reserve,
            maximum_external_usd=external,
            events=parse_events(
                edited, rate, markup, fee
            ),
            risk_config=config,
        )

    except (ValueError, TypeError, OverflowError) as exc:
        validation_error = str(exc)

    result_key = PREFIX + "assessment_result"
    saved = st.session_state.get(result_key)

    # Prevent reports from being reused after inputs change.
    if saved is not None and (
        profile is None or saved[0] != profile
    ):
        st.session_state.pop(result_key, None)
        saved = None

    with assessment_tab:

        st.subheader("Personalized financial assessment")

        if validation_error:
            st.error(validation_error)

        elif profile is not None:
            overview = profile_overview(profile)

            a, b, c = st.columns(3)

            a.metric(
                "Resources before transfer costs",
                money(overview["aggregate_resources_usd"]),
            )

            b.metric(
                "Base education obligations",
                money(overview["base_expenses_usd"]),
            )

            c.metric(
                "Aggregate funding buffer",
                money(overview["aggregate_buffer_usd"]),
            )

        if st.button(
            "Run personalized assessment",
            type="primary",
            disabled=profile is None,
            key=PREFIX + "run",
        ):
            st.session_state.pop(result_key, None)
            saved = None

            try:
                with st.spinner(
                    "Evaluating financial risks and strategies..."
                ):
                    assessment = assess_customer(
                        profile,
                        simulations=int(simulations),
                        seed=int(seed),
                    )

                saved = (profile, assessment)
                st.session_state[result_key] = saved

            except (ValueError, TypeError, OverflowError) as exc:
                st.error(str(exc))

        if saved is not None:
            render_assessment(*saved)
        else:
            st.info(
                "Run the assessment after reviewing your "
                "financial profile and payment schedule."
            )

    with report_tab:

        st.subheader(
            "Personalized Financial Intelligence Report"
        )

        if saved is None:
            st.info(
                "Complete a current financial assessment "
                "before downloading your report."
            )

        else:
            report_profile, assessment = saved

            st.write(
                f"Report prepared for {report_profile.name}"
            )

            st.caption(
                "Reports contain your financial inputs. "
                "Share only with intended recipients."
            )

            a, b, c = st.columns(3)

            a.download_button(
                "Download HTML report",
                data=render_financial_report(
                    report_profile, assessment
                ),
                file_name="borderwise_financial_report.html",
                mime="text/html",
                key=PREFIX + "html",
            )

            b.download_button(
                "Download JSON assessment",
                data=export_assessment_json(
                    report_profile, assessment
                ),
                file_name="borderwise_assessment.json",
                mime="application/json",
                key=PREFIX + "json",
            )

            c.download_button(
                "Download CSV schedule",
                data=export_cashflow_csv(assessment),
                file_name="borderwise_cashflow.csv",
                mime="text/csv",
                key=PREFIX + "csv",
            )

    st.divider()

    st.caption(
        "BorderWise provides educational decision support, "
        "not guarantees of funding or future financial outcomes."
    )
