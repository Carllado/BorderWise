"""Customer-friendly interpretation of assessment results."""

import streamlit as st


def build_readiness_summary(assessment):
    overview = assessment["overview"]
    risk = assessment["risk"]
    capital = assessment["capital"]

    structural = overview["structural_gap_usd"]
    scheduled = overview["maximum_shortfall_usd"]
    failed = overview["failed_transfers"]
    probability = risk["financial_risk_probability"]

    if structural > 0:
        headline = "Your plan has an overall funding deficit"
        level = "error"
    elif scheduled > 0 or failed > 0:
        headline = "Your payment plan needs attention"
        level = "warning"
    elif probability >= 0.05:
        headline = "Your plan remains exposed to uncertainty"
        level = "warning"
    elif not capital["target_achievable"]:
        headline = "Review your risk and reserve requirements"
        level = "warning"
    else:
        headline = "Your plan appears resilient under modeled assumptions"
        level = "success"

    if structural > 0:
        affordability = (
            f"Modeled resources fall short of base obligations "
            f"by ${structural:,.2f}, before transfer costs."
        )
    else:
        affordability = (
            "Aggregate resources cover base obligations "
            "before transfer costs. This does not guarantee "
            "that funds will be available on payment dates."
        )

    if scheduled > 0:
        readiness = (
            f"The payment schedule contains a projected "
            f"funding gap of ${scheduled:,.2f}."
        )

        if overview["first_shortfall_date"]:
            readiness += (
                " First projected shortage: "
                + str(overview["first_shortfall_date"])
                + "."
            )
    else:
        readiness = (
            "No scheduled USD funding gap was identified "
            "under the baseline assumptions."
        )

    if failed > 0:
        readiness += (
            f" Failed scheduled transfers: {failed}."
        )

    resilience = (
        f"{probability:.2%} of simulated scenarios "
        "encountered a modeled financial risk event. "
        "This is a simulated frequency, not a forecast."
    )

    if capital["target_achievable"]:
        alternatives = (
            "At least one evaluated funding strategy "
            "satisfies both modeled risk and household "
            "reserve targets."
        )
    else:
        alternatives = (
            "None of the evaluated funding strategies "
            "satisfies both modeled risk and household "
            "reserve targets. Other strategies may exist."
        )

    return {
        "headline": headline,
        "level": level,
        "affordability": affordability,
        "readiness": readiness,
        "resilience": resilience,
        "alternatives": alternatives,
    }


def render_financial_readiness(assessment):
    summary = build_readiness_summary(assessment)

    st.subheader("Your financial readiness")

    getattr(st, summary["level"])(summary["headline"])

    a, b = st.columns(2)

    with a:
        with st.container(border=True):
            st.markdown("**01 | Overall affordability**")
            st.write(summary["affordability"])

        with st.container(border=True):
            st.markdown("**03 | Financial resilience**")
            st.write(summary["resilience"])

    with b:
        with st.container(border=True):
            st.markdown("**02 | Payment readiness**")
            st.write(summary["readiness"])

        with st.container(border=True):
            st.markdown("**04 | Funding alternatives**")
            st.write(summary["alternatives"])

    st.caption(
        "This summary interprets your current assessment. "
        "Review the detailed results and household action "
        "plan below. Outcomes depend on your assumptions."
    )
