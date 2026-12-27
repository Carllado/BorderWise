"""
BorderWise V13.4
Cross-border financial intelligence platform.
"""

from dataclasses import replace
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from engine.fx import (
    transfer_cost,
    funding_resilience,
    break_even_rate,
    sensitivity_analysis
)

from engine.cashflow import (
    project_cashflow,
    cashflow_stress_test
)

from data.demo_profiles import taiwan_student
from ui.risk_intelligence import render_risk_intelligence
from ui.macro_intelligence import render_macro_intelligence
from ui.education_intelligence import render_education_intelligence
from ui.capital_intelligence import render_capital_intelligence
from ui.financing_intelligence import render_financing_intelligence
from ui.customer_experience import render_customer_experience
from ui.decision_intelligence import render_decision_intelligence
from ui.market_intelligence import render_market_intelligence
from ui.branding import (
    render_sidebar_brand,
    render_hero,
    render_demo_case,
    render_feature_guide,
)


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="BorderWise | Financial Intelligence",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #DCE4EE;
    padding: 18px;
    border-radius: 12px;
}
[data-testid="stMetricValue"] {
    font-weight: 650;
    font-size: 1.7rem;
}
</style>
""", unsafe_allow_html=True)


def usd(value):
    return f"${value:,.0f}"


def home_money(value):
    return f"{currency} {value:,.0f}"


def chart_style(fig):
    fig.update_layout(
        template="plotly_white",
        font=dict(color="#14243B"),
        margin=dict(l=15, r=15, t=40, b=15),
        legend=dict(orientation="h", y=1.12),
        hovermode="x unified"
    )
    return fig


# --------------------------------------------------
# SIDEBAR AND SCENARIO INPUTS
# --------------------------------------------------

with st.sidebar:
    render_sidebar_brand()

    page = st.radio(
        "Navigation",
        [
            "My Financial Plan",
            "Overview",
            "Market Intelligence",
            "Currency Risk Lab",
            "Cash Flow Planner",
            "Risk Intelligence",
            "Decision Intelligence",
            "Macroeconomic Intelligence",
            "Education Investment Intelligence",
            "Capital Optimization Intelligence",
            "Education Financing Intelligence",
            "Methodology"
        ]
    )

    st.divider()
    with st.expander(
        "Laboratory settings",
        expanded=page not in (
            "My Financial Plan",
            "Market Intelligence",
        ),
    ):
        st.subheader("Laboratory financial profile")
        st.caption("These inputs apply to standalone laboratories, "
                   "not My Financial Plan or Market Intelligence.")

        profiles = {
            "Taiwan (TWD)": ("TWD", 32.0, 1200000.0),
            "Japan (JPY)": ("JPY", 150.0, 5600000.0),
            "India (INR)": ("INR", 85.0, 3200000.0),
            "South Korea (KRW)": ("KRW", 1400.0, 52500000.0)
        }

        profile = st.selectbox(
            "Home currency",
            list(profiles.keys())
        )

        currency, default_rate, default_funding = (
            profiles[profile]
        )

        exchange_rate = st.number_input(
            f"Exchange rate ({currency}/USD)",
            min_value=0.0001,
            value=default_rate,
            format="%.4f",
            key=f"rate_{currency}"
        )

        initial_home = st.number_input(
            f"Home-currency savings ({currency})",
            min_value=0.0,
            value=default_funding,
            step=10000.0,
            key=f"funding_{currency}"
        )

        initial_usd = st.number_input(
            "Starting USD balance",
            min_value=0.0,
            value=5000.0,
            step=500.0
        )

        markup = st.number_input(
            "Transfer markup (%)",
            min_value=0.0,
            max_value=20.0,
            value=0.5,
            step=0.1
        )

        fixed_fee = st.number_input(
            f"Fixed transfer fee ({currency})",
            min_value=0.0,
            value=float(round(default_rate * 500 / 32)),
            key=f"fee_{currency}"
        )

        st.divider()
        st.subheader("Stress scenario")

        shock = st.slider(
            "Exchange-rate shock (%)",
            -20, 30, 0
        )

        emergency = st.number_input(
            "Emergency expense (USD)",
            min_value=0.0,
            value=2500.0,
            step=100.0
        )

        delay_days = st.slider(
            "First transfer delay (days)",
            0, 30, 0
        )

        st.caption(
            "All default rates and profiles are "
            "illustrative, not live market data."
        )


# --------------------------------------------------
# BUILD SCENARIO
# --------------------------------------------------

profile_data = taiwan_student(emergency)

events = []
first_transfer = True

for event in profile_data["events"]:
    if event.kind == "transfer":
        event_date = event.date

        if first_transfer:
            event_date = (
                date.fromisoformat(event.date)
                + timedelta(days=delay_days)
            ).isoformat()

            first_transfer = False

        event = replace(
            event,
            date=event_date,
            exchange_rate=exchange_rate,
            markup_pct=markup,
            fixed_fee=fixed_fee
        )

    events.append(event)


result = project_cashflow(
    initial_home,
    initial_usd,
    events,
    fx_shock_pct=shock
)

baseline = project_cashflow(
    initial_home,
    initial_usd,
    events,
    fx_shock_pct=0
)

timeline = pd.DataFrame(result["timeline"])

timeline["date"] = pd.to_datetime(
    timeline["date"]
)

opening = pd.DataFrame([{
    "date": pd.Timestamp("2027-01-01"),
    "name": "Opening balance",
    "usd_balance": initial_usd,
    "home_balance": initial_home,
    "shortfall": 0.0
}])

plot_data = pd.concat(
    [opening, timeline],
    ignore_index=True
)


# --------------------------------------------------
# REUSABLE VISUAL COMPONENTS
# --------------------------------------------------

def liquidity_chart():
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=plot_data["date"],
        y=plot_data["usd_balance"],
        mode="lines+markers",
        name="Projected USD balance",
        line=dict(color="#2563EB", width=3),
        customdata=plot_data["name"],
        hovertemplate=(
            "%{customdata}<br>"
            "Balance: $%{y:,.2f}"
            "<extra></extra>"
        )
    ))

    gaps = plot_data[
        plot_data["usd_balance"] < 0
    ]

    fig.add_trace(go.Scatter(
        x=gaps["date"],
        y=gaps["usd_balance"],
        mode="markers",
        name="Funding gap",
        marker=dict(
            color="#DC2626",
            size=11
        )
    ))

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="#DC2626"
    )

    fig.update_yaxes(
        tickprefix="$",
        title="Projected USD balance"
    )

    fig.update_xaxes(title="Payment timeline")

    st.plotly_chart(
        chart_style(fig),
        width="stretch"
    )


def risk_summary():
    if result["maximum_shortfall"] > 0:
        st.error(
            "Liquidity risk detected: "
            f"maximum funding gap of "
            f"{usd(result['maximum_shortfall'])}. "
            f"First gap: "
            f"{result['first_shortfall_date']}."
        )

    if result["failed_transfers"] > 0:
        st.warning(
            f"{result['failed_transfers']} "
            "scheduled international transfer(s) "
            "cannot be fully funded."
        )

    if result["status"] == "FUNDED":
        st.success(
            "No funding gaps or failed transfers "
            "were detected in this scenario."
        )


# --------------------------------------------------
# PAGE 1: OVERVIEW
# --------------------------------------------------

if page == "My Financial Plan":

    render_customer_experience()


elif page == "Overview":

    st.title("Financial overview")

    st.caption(
        f"{currency} → USD | "
        "January–March 2027 | Illustrative profile"
    )

    render_hero()

    st.info(
        "Start with My Financial Plan in the sidebar "
        "to create a personalized education funding "
        "assessment and downloadable report."
    )

    render_demo_case()

    st.divider()

    st.subheader("Your active financial scenario")
    st.caption(
        "The following assessment responds to "
        "your current sidebar inputs."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Maximum funding gap",
        usd(result["maximum_shortfall"])
    )

    c2.metric(
        "Ending USD balance",
        usd(result["ending_usd"])
    )

    c3.metric(
        "Remaining home funding",
        home_money(result["ending_home"])
    )

    c4.metric(
        "Failed transfers",
        result["failed_transfers"]
    )

    risk_summary()

    st.subheader("Projected liquidity")
    liquidity_chart()

    left, right = st.columns(2)

    with left:
        st.subheader("Financial obligations")

        expenses = timeline[
            timeline["kind"] == "expense"
        ].copy()

        def category(name):
            name = name.lower()

            if "tuition" in name:
                return "Tuition"
            if "rent" in name:
                return "Housing"
            if "emergency" in name:
                return "Emergency"

            return "Living expenses"

        expenses["category"] = (
            expenses["name"].apply(category)
        )

        grouped = expenses.groupby(
            "category",
            as_index=False
        )["amount"].sum()

        fig = px.pie(
            grouped,
            names="category",
            values="amount",
            hole=0.58,
            color="category",
            color_discrete_map={
                "Tuition": "#2563EB",
                "Housing": "#64748B",
                "Living expenses": "#93C5FD",
                "Emergency": "#D97706"
            }
        )

        st.plotly_chart(
            chart_style(fig),
            width="stretch"
        )

    with right:
        st.subheader("Risk assessment")

        st.metric(
            "First funding gap",
            result["first_shortfall_date"] or "None"
        )

        st.metric(
            "Additional starting USD liquidity",
            usd(result["additional_starting_usd"])
        )

        st.metric(
            "Total transfer fees",
            home_money(result["total_transfer_fees"])
        )

        st.caption(
            "Additional starting liquidity addresses "
            "modeled USD gaps, but does not necessarily "
            "resolve failed home-currency transfers."
        )


    st.divider()
    render_feature_guide()


# --------------------------------------------------
# PAGE 2: CURRENCY RISK LAB
# --------------------------------------------------

elif page == "Market Intelligence":

    render_market_intelligence()


elif page == "Currency Risk Lab":

    st.title("Currency Risk Lab")

    st.write(
        "Explore how exchange rates and transfer "
        "fees affect international education costs."
    )

    annual_usd = st.number_input(
        "Total USD obligation",
        min_value=1.0,
        value=81000.0,
        step=1000.0
    )

    available = st.number_input(
        f"Funding available for this analysis ({currency})",
        min_value=0.0,
        value=round(
            2700000 * default_rate / 32, 2
        ),
        key=f"annual_funding_{currency}"
    )

    stressed = exchange_rate * (
        1 + shock / 100
    )

    cost = transfer_cost(
        annual_usd,
        stressed,
        markup,
        fixed_fee
    )

    base_cost = transfer_cost(
        annual_usd,
        exchange_rate,
        markup,
        fixed_fee
    )

    resilience = funding_resilience(
        available,
        cost.total_cost
    )

    threshold = break_even_rate(
        available,
        annual_usd,
        markup,
        fixed_fee
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total funding requirement",
        home_money(cost.total_cost)
    )

    c2.metric(
        "Remaining funding buffer",
        home_money(resilience["buffer"])
    )

    c3.metric(
        "Break-even exchange rate",
        f"{threshold:.4f}"
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Stressed FX rate",
        f"{stressed:.4f}"
    )

    c5.metric(
        "Additional currency cost",
        home_money(
            cost.total_cost - base_cost.total_cost
        )
    )

    c6.metric(
        "Total transfer fees",
        home_money(cost.total_fees)
    )

    if resilience["shortfall"] > 0:
        st.error(
            "Modeled funding shortage: "
            + home_money(resilience["shortfall"])
        )
    else:
        st.success(
            "Available funding covers this scenario."
        )

    sensitivity = pd.DataFrame(
        sensitivity_analysis(
            annual_usd,
            exchange_rate,
            available,
            markup,
            fixed_fee,
            shocks=list(range(-20, 31))
        )
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=sensitivity["shock_pct"],
        y=sensitivity["total_cost"],
        mode="lines",
        name="Required funding",
        line=dict(color="#2563EB", width=3)
    ))

    fig.add_hline(
        y=available,
        line_dash="dash",
        line_color="#DC2626",
        annotation_text="Available funding"
    )

    fig.add_trace(go.Scatter(
        x=[shock],
        y=[cost.total_cost],
        mode="markers",
        name="Selected scenario",
        marker=dict(size=12, color="#D97706")
    ))

    fig.update_xaxes(
        title="Exchange-rate shock (%)"
    )

    fig.update_yaxes(
        title=f"Funding requirement ({currency})"
    )

    st.plotly_chart(
        chart_style(fig),
        width="stretch"
    )

    st.subheader("Transfer cost breakdown")

    st.dataframe(
        pd.DataFrame({
            "Component": [
                "Base conversion",
                "Provider markup",
                "Fixed fee",
                "Total requirement"
            ],
            currency: [
                cost.base_cost,
                cost.markup_cost,
                cost.fixed_fee,
                cost.total_cost
            ]
        }),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "This laboratory models a single aggregate "
        "transfer. It is separate from the quarterly "
        "cash flow profile."
    )


# --------------------------------------------------
# PAGE 3: CASH FLOW PLANNER
# --------------------------------------------------

elif page == "Cash Flow Planner":

    st.title("Cash Flow Planner")

    st.write(
        "Identify financial shortages before "
        "important payment deadlines."
    )

    risk_summary()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Maximum shortfall",
        usd(result["maximum_shortfall"])
    )

    c2.metric(
        "Ending USD balance",
        usd(result["ending_usd"])
    )

    c3.metric(
        "First shortage",
        result["first_shortfall_date"] or "None"
    )

    liquidity_chart()

    st.subheader("Home-currency funding")

    fig = px.line(
        plot_data,
        x="date",
        y="home_balance",
        markers=True,
        labels={
            "date": "Date",
            "home_balance": f"Balance ({currency})"
        }
    )

    fig.update_traces(
        line=dict(color="#2563EB", width=3)
    )

    st.plotly_chart(
        chart_style(fig),
        width="stretch"
    )

    st.subheader("Payment and transfer timeline")

    display = timeline[[
        "date",
        "name",
        "kind",
        "amount",
        "usd_balance",
        "home_balance",
        "shortfall",
        "status"
    ]].copy()

    display["date"] = (
        display["date"].dt.strftime("%Y-%m-%d")
    )

    st.dataframe(
        display,
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Download cash flow report (CSV)",
        data=display.to_csv(index=False),
        file_name="borderwise_cashflow.csv",
        mime="text/csv"
    )

    st.subheader("Exchange-rate stress test")

    stress = pd.DataFrame(
        cashflow_stress_test(
            initial_home,
            initial_usd,
            events
        )
    )

    fig = px.bar(
        stress,
        x="shock_pct",
        y="maximum_shortfall",
        color="status",
        color_discrete_map={
            "AT_RISK": "#DC2626",
            "FUNDED": "#059669"
        },
        labels={
            "shock_pct": "FX shock (%)",
            "maximum_shortfall": "Maximum USD gap"
        }
    )

    st.plotly_chart(
        chart_style(fig),
        width="stretch"
    )

    st.dataframe(
        stress,
        hide_index=True,
        width="stretch"
    )


# --------------------------------------------------
# PAGE 4: METHODOLOGY
# --------------------------------------------------

elif page == "Risk Intelligence":

    simulation_events = [
        replace(
            event,
            exchange_rate=exchange_rate,
            markup_pct=markup,
            fixed_fee=fixed_fee
        )
        if event.kind == "transfer"
        else event
        for event in taiwan_student()["events"]
    ]

    render_risk_intelligence(
        initial_home,
        initial_usd,
        simulation_events,
        currency
    )


elif page == "Decision Intelligence":

    simulation_events = [
        replace(
            event,
            exchange_rate=exchange_rate,
            markup_pct=markup,
            fixed_fee=fixed_fee
        )
        if event.kind == "transfer"
        else event
        for event in taiwan_student()["events"]
    ]

    render_decision_intelligence(
        initial_home,
        initial_usd,
        simulation_events
    )


elif page == "Macroeconomic Intelligence":

    simulation_events = [
        replace(
            event,
            exchange_rate=exchange_rate,
            markup_pct=markup,
            fixed_fee=fixed_fee
        )
        if event.kind == "transfer"
        else event
        for event in taiwan_student()["events"]
    ]

    render_macro_intelligence(
        initial_home,
        initial_usd,
        simulation_events,
        currency
    )


elif page == "Education Investment Intelligence":

    render_education_intelligence()


elif page == "Capital Optimization Intelligence":

    simulation_events = [
        replace(
            event,
            exchange_rate=exchange_rate,
            markup_pct=markup,
            fixed_fee=fixed_fee
        )
        if event.kind == "transfer"
        else event
        for event in taiwan_student()["events"]
    ]

    render_capital_intelligence(
        initial_home,
        initial_usd,
        simulation_events,
        exchange_rate,
        currency,
        markup,
        fixed_fee
    )


elif page == "Education Financing Intelligence":

    render_financing_intelligence()


elif page == "Methodology":

    st.title("Methodology and transparency")

    st.subheader("Financial model")

    st.write(
        "BorderWise separates home-currency "
        "funding from USD spending liquidity."
    )

    st.latex(
        r"C = U R (1+s)+F"
    )

    st.write(
        "U is the USD obligation, R is the home "
        "currency per USD exchange rate, s is the "
        "decimal provider markup, and F is the "
        "fixed transfer fee."
    )

    st.latex(
        r"B_t=B_{t-1}+I_t-E_t"
    )

    st.latex(
        r"L=\max(0,-\min_t B_t)"
    )


    st.subheader("Probabilistic financial modeling")

    st.markdown("""
**M07 | Monte Carlo simulation**

Simulates uncertain FX shocks, emergency expenses,
and first-transfer delays using configurable
probability distributions and a reproducible seed.

**M08 | Financial risk probability**

Estimates the proportion of simulated scenarios
with a liquidity shortage, failed transfer, or both.
    """)

    st.latex(
        r"\hat{P}_{risk}=\frac{1}{N}"
        r"\sum_{i=1}^{N}\mathbf{1}"
        r"(L_i>0\ \mathrm{or}\ F_i>0)"
    )

    st.markdown("""
**M09 | Financial resilience percentiles**

Uses the nearest-rank empirical percentile of
maximum funding gaps to estimate liquidity
requirements under selected assumptions.
    """)

    st.latex(
        r"Q_p=L_{(\lceil pN\rceil)}"
    )

    st.markdown("""
**M10 | Reserve sensitivity**

Estimates the remaining liquidity shortage
probability after adding a starting USD reserve.
    """)

    st.latex(
        r"\hat{P}_{shortfall}(B)="
        r"\frac{1}{N}\sum_{i=1}^{N}"
        r"\mathbf{1}(L_i>B)"
    )

    st.caption(
        "Probability estimates are conditional on "
        "illustrative assumptions, not calibrated "
        "predictions of real financial outcomes."
    )

    st.subheader("Advanced financial intelligence")

    st.markdown("""
**M11 | Advanced quantitative risk**

Measures expected maximum funding gaps, empirical
Value at Risk, Conditional Value at Risk and
Monte Carlo sampling confidence intervals.

**M12 | Controlled risk attribution**

Replays paired scenarios while neutralizing selected
uncertainty factors. Individual effects are not
necessarily additive.

**M13 | Customer simulation laboratory**

Evaluates six synthetic financial profiles across
different funding vulnerabilities and compares
available financial interventions.

Synthetic experiments validate model behavior,
not real-world customer outcomes or market demand.
    """)

    st.subheader("Macroeconomic intelligence")

    st.markdown("""
**M14 | Economic scenario modeling**

Applies hypothetical exchange-rate, expense,
future funding and transfer-delay shocks.

**M15 | Paired macroeconomic stress testing**

Compares economic environments using common
random draws, expected funding gaps and tail risk.

**M16 | Customer macroeconomic validation**

Evaluates six synthetic customers across nine
economic environments, reporting 540,000
simulated trajectories at seed 42.

These experiments are not calibrated economic
forecasts or evidence of real customer outcomes.
    """)

    st.subheader("Education investment intelligence")

    st.markdown("""
**M17 | Investment mathematics**

Evaluates incremental cash flows using net present
value, internal rate of return, return on investment
and discounted payback.

**M18 | Education pathway modeling**

Compares education costs, scholarships, expected
career earnings and alternative earnings over a
common evaluation horizon.

**M19 | Investment sensitivity and thresholds**

Calculates economic break-even earnings, employment
probability, education costs and scholarship requirements.
These thresholds are conditional on model assumptions,
not affordability or borrowing recommendations.
    """)

    st.subheader("Capital optimization intelligence")

    st.markdown("""
**M20 | Capital allocation accounting**

Separates internal currency conversion from external
funding, preserving capital accounting and transfer fees.

**M21 | Constrained capital optimization**

Evaluates discrete allocations under immediate capital
constraints, financial risk targets and reserve exposure.
Identifies non-dominated strategies and the minimum
external funding among qualifying evaluated allocations.

**M22 | Customer capital optimization laboratory**

Evaluates six synthetic households across 576 candidate
allocations, reporting 576,000 modeled trajectories
using 1,000 simulations per candidate and seed 42.

Observed probabilities are conditional model estimates.
Grid search does not guarantee a global optimum.
    """)


    st.subheader("Education financing intelligence")

    st.markdown("""
**M23 | Education loan mathematics**

Models fixed-rate amortization, origination fees,
grace periods, additional payments, net loan
proceeds and lifetime financing costs.

**M24 | Repayment affordability and financing risk**

Evaluates repayment capacity using modeled income,
taxes, living expenses, existing debt and savings
requirements. Separates funding sufficiency from
repayment affordability.

Evaluates eight hypothetical economic stress
conditions and financing-adjusted investment NPV.

**M25 | Customer financing laboratory**

Evaluates six synthetic financial profiles across
four hypothetical income levels and eight financing
alternatives, producing 192 combinations and
1,536 stress-condition evaluations.

These experiments do not establish loan eligibility,
actual repayment probabilities or lender approval.
    """)

    st.subheader("Personalized financial intelligence")

    st.markdown("""
**M26 | Unified customer financial profile**

Connects household resources, transfer assumptions,
planning dates, financial obligations and reserve
constraints through one validated financial profile.

**M27 | Personalized financial assessment**

Combines structural funding analysis, scheduled
liquidity, probabilistic risk, risk attribution
and constrained capital strategy evaluation.

**M28 | Portable financial intelligence reports**

Exports personalized financial assessments in
HTML, JSON and CSV formats.

**M29 | Unified customer experience**

Provides editable financial assumptions and payment
schedules, assessment execution, report generation
and stale-result invalidation.

Customer information is held in the active session.
No bank credentials or account registration are required.
    """)

    st.subheader("Engineering validation")

    st.write(
        "The V13.3 reporting checkpoint passed "
        "767 automated tests during local development. "
        "The V13.4 customer dashboard independently "
        "passed 16 additional tests."
    )

    st.subheader("Model limitations")

    st.markdown("""
- Default financial profiles and exchange rates
  are fictional.
- No live banking or payment processing.
- No calibrated prediction of future currency prices.
- Transfers are all-or-nothing.
- Negative balances represent projected unmet
  obligations, not authorized overdrafts.
- Transfer delays are manually simulated.
- This prototype does not provide personalized
  financial advice.
""")

    st.subheader("Privacy")

    st.write(
        "No bank credentials or account numbers "
        "are required. Use hypothetical financial "
        "inputs when evaluating this prototype."
    )


st.divider()

st.caption(
    "BorderWise V13.4 | Global FinTech Challenge 2026 "
    "| Educational financial risk prototype"
)
