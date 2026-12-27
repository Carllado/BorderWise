"""BorderWise product identity and demonstration components."""

import base64
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st


BRAND = {
    "navy": "#10243C",
    "blue": "#2563EB",
    "teal": "#0F766E",
    "red": "#DC2626",
    "amber": "#D97706",
    "background": "#F8FAFC",
    "muted": "#64748B",
}

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "assets" / "branding" / "borderwise.svg"


def logo_uri():
    encoded = base64.b64encode(
        LOGO.read_bytes()
    ).decode("utf-8")

    return f"data:image/svg+xml;base64,{encoded}"


def render_sidebar_brand():
    st.markdown(
        f"""
        <div style="
            display:flex;
            align-items:center;
            gap:12px;
            margin-bottom:8px;
        ">
            <img src="{logo_uri()}"
                 width="42"
                 height="42"
                 alt="BorderWise logo">
            <div style="
                font-size:1.35rem;
                font-weight:750;
                color:#10243C;
            ">
                BorderWise
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption("Cross-border financial intelligence")


def render_hero():
    """Render the BorderWise product introduction."""

    html = (
        '<div style="'
        'background:linear-gradient(120deg,#10243C,#193B5A);'
        'border-radius:14px;'
        'padding:28px 30px;'
        'color:#FFFFFF;'
        'margin:12px 0 24px 0;">'

        '<div style="'
        'color:#93C5FD;'
        'font-size:0.78rem;'
        'font-weight:700;'
        'letter-spacing:1.5px;">'
        'BORDERWISE | FINANCIAL INTELLIGENCE'
        '</div>'

        '<div style="'
        'font-size:2rem;'
        'font-weight:750;'
        'line-height:1.2;'
        'margin:14px 0;">'
        'Financial clarity across borders.'
        '</div>'

        '<div style="'
        'font-size:1rem;'
        'color:#E2E8F0;'
        'line-height:1.6;">'
        'Understand your exposure. '
        'Anticipate funding gaps. '
        'Evaluate your options.'
        '</div>'

        '<div style="'
        'color:#93C5FD;'
        'font-size:0.85rem;'
        'margin-top:18px;">'
        'Built for international students '
        'and their families.'
        '</div>'

        '</div>'
    )

    st.html(html)



def render_demo_case():
    """Fixed V5 reference case, not the active user scenario."""

    st.subheader("What financial intelligence can reveal")

    st.caption(
        "Reference demonstration | Taiwan to United States | "
        "10,000 simulations per strategy | Seed 42"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Demo baseline combined risk",
        "69.36%"
    )

    b.metric(
        "Demo combined strategy risk",
        "1.46%"
    )

    c.metric(
        "Demo modeled risk reduction",
        "67.90 pp"
    )

    strategies = [
        "Combined intervention",
        "Transfer 7 days earlier",
        "Baseline funding plan",
    ]

    risks = [1.46, 16.70, 69.36]

    fig = go.Figure(
        go.Bar(
            x=risks,
            y=strategies,
            orientation="h",
            marker_color=[
                BRAND["teal"],
                BRAND["blue"],
                BRAND["red"],
            ],
            text=[f"{risk:.2f}%" for risk in risks],
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "%{y}<br>"
                "Combined modeled risk: %{x:.2f}%"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        template="plotly_white",
        height=250,
        margin=dict(l=10, r=30, t=15, b=15),
        xaxis=dict(
            title="Combined modeled risk (%)",
            range=[0, 100],
        ),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="branding_reference_demo",
    )

    st.markdown(
        "**Reference insight:** Advancing the first "
        "transfer by seven days and adding $2,500 "
        "in accessible USD reserves reduced combined "
        "modeled risk from 69.36% to 1.46%."
    )

    st.caption(
        "Fixed reference results from V5.0. These values "
        "do not change with the sidebar inputs. "
        "They are illustrative simulation results, "
        "not calibrated forecasts or guarantees. "
        "Use Decision Intelligence to evaluate "
        "the active financial profile."
    )


def render_feature_guide():
    st.subheader("Explore BorderWise")

    with st.container(border=True):
        st.markdown("**Start here | My Financial Plan**")
        st.caption(
            "Create a personalized financial profile, "
            "edit payment schedules, evaluate funding risks "
            "and download your financial intelligence report."
        )

    with st.container(border=True):
        st.markdown("**Market Intelligence | Historical economic data**")
        st.caption(
            "Explore historical exchange rates, currency volatility, "
            "education funding exposure and US economic conditions "
            "using FRED reference observations."
        )

    left, right = st.columns(2)

    with left:
        with st.container(border=True):
            st.markdown("**01 | Currency Risk Lab**")
            st.caption(
                "Understand exchange-rate exposure, "
                "transfer costs and funding thresholds."
            )

        with st.container(border=True):
            st.markdown("**03 | Risk Intelligence**")
            st.caption(
                "Explore uncertain financial outcomes "
                "using Monte Carlo simulation."
            )

    with right:
        with st.container(border=True):
            st.markdown("**02 | Cash Flow Planner**")
            st.caption(
                "Identify liquidity shortages before "
                "important payment deadlines."
            )

        with st.container(border=True):
            st.markdown("**04 | Decision Intelligence**")
            st.caption(
                "Compare transfer timing, reserves "
                "and financial strategy trade-offs."
            )

    with st.container(border=True):
        st.markdown("**05 | Macroeconomic Intelligence**")
        st.caption(
            "Explore economic shocks, funding resilience "
            "and customer stress-testing research."
        )

    with st.container(border=True):
        st.markdown("**06 | Education Investment Intelligence**")
        st.caption(
            "Compare education pathways, career earnings, "
            "investment returns and economic break-even thresholds."
        )

    with st.container(border=True):
        st.markdown("**07 | Capital Optimization Intelligence**")
        st.caption(
            "Balance accessible liquidity, external funding, "
            "transfer timing and household financial reserves."
        )

    with st.container(border=True):
        st.markdown("**08 | Education Financing Intelligence**")
        st.caption(
            "Evaluate education loan costs, repayment "
            "capacity and financing resilience."
        )

    st.caption(
        "Select a module using the sidebar navigation."
    )
