import pytest

from streamlit.testing.v1 import AppTest

from ui.financial_readiness import build_readiness_summary


def assessment(
    structural=0,
    scheduled=0,
    failed=0,
    probability=0,
    achievable=True,
):
    return {
        "overview": {
            "structural_gap_usd": structural,
            "maximum_shortfall_usd": scheduled,
            "failed_transfers": failed,
            "first_shortfall_date": (
                "2027-02-15" if scheduled else None
            ),
        },
        "risk": {
            "financial_risk_probability": probability,
        },
        "capital": {
            "target_achievable": achievable,
        },
    }


def test_structural_deficit():
    result = build_readiness_summary(
        assessment(structural=10123.53)
    )

    assert result["level"] == "error"
    assert "$10,123.53" in result["affordability"]


def test_scheduled_shortfall():
    result = build_readiness_summary(
        assessment(scheduled=700)
    )

    assert result["level"] == "warning"
    assert "$700.00" in result["readiness"]
    assert "2027-02-15" in result["readiness"]


def test_failed_transfers():
    result = build_readiness_summary(
        assessment(failed=2)
    )

    assert result["level"] == "warning"
    assert "Failed scheduled transfers: 2" in result["readiness"]


def test_financial_uncertainty():
    result = build_readiness_summary(
        assessment(probability=0.665)
    )

    assert result["level"] == "warning"
    assert "66.50%" in result["resilience"]
    assert "not a forecast" in result["resilience"]


def test_resilient_household():
    result = build_readiness_summary(assessment())

    assert result["level"] == "success"
    assert "0.00%" in result["resilience"]
    assert "under modeled assumptions" in result["headline"]


def test_unachievable_targets():
    result = build_readiness_summary(
        assessment(achievable=False)
    )

    assert result["level"] == "warning"
    assert "None of the evaluated" in result["alternatives"]
    assert "Other strategies may exist" in result["alternatives"]


def test_risk_threshold():
    below = build_readiness_summary(
        assessment(probability=0.049)
    )

    at = build_readiness_summary(
        assessment(probability=0.05)
    )

    assert below["level"] == "success"
    assert at["level"] == "warning"


def test_readiness_dashboard_integration():
    app = AppTest.from_string(
        "from ui.customer_experience import "
        "render_customer_experience\n"
        "render_customer_experience()",
        default_timeout=120,
    ).run()

    button = next(
        item for item in app.button
        if item.label == "Run personalized assessment"
    )

    button.click().run()

    assert not app.exception

    assert any(
        item.value == "Your financial readiness"
        for item in app.subheader
    )

    content = "\n".join(
        item.value for item in app.markdown
    )

    assert "Overall affordability" in content
    assert "Payment readiness" in content
    assert "Financial resilience" in content
    assert "Funding alternatives" in content
    assert "$700.00" in content
    assert "66.50%" in content

    metrics = {
        item.label: item.value
        for item in app.metric
    }

    assert metrics["Modeled financial risk"] == "66.50%"
    assert metrics["Maximum scheduled funding gap"] == "$700.00"

    assert len(app.get("download_button")) == 3
