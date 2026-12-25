"""Integration tests for the V5 Decision Intelligence dashboard."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def assert_no_errors(app):
    assert len(app.exception) == 0, [
        str(error) for error in app.exception
    ]


def widget_by_label(widgets, label):
    for widget in widgets:
        if widget.label == label:
            return widget

    raise AssertionError(f"Widget not found: {label}")


def metric_value(app, label):
    return widget_by_label(app.metric, label).value


def submit_comparison(app):
    widget_by_label(
        app.button,
        "Compare financial strategies"
    ).click()

    app.run()
    assert_no_errors(app)


@pytest.fixture
def decision_app():
    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=60
    )

    app.run()
    assert_no_errors(app)

    navigation = next(
        widget for widget in app.radio
        if "Decision Intelligence" in widget.options
    )

    navigation.set_value("Decision Intelligence")
    app.run()

    assert_no_errors(app)

    return app


def test_decision_page_loads(decision_app):
    assert_no_errors(decision_app)

    assert any(
        title.value == "Decision Intelligence"
        for title in decision_app.title
    )


def test_default_baseline_risk(decision_app):
    assert metric_value(
        decision_app,
        "Baseline combined risk"
    ) == "69.36%"


def test_default_lowest_risk(decision_app):
    assert metric_value(
        decision_app,
        "Lowest modeled risk"
    ) == "1.46%"


def test_default_risk_reduction(decision_app):
    assert metric_value(
        decision_app,
        "Maximum risk reduction"
    ) == "67.90 pp"


def test_default_p95_gap(decision_app):
    assert metric_value(
        decision_app,
        "Lowest-risk strategy P95 gap"
    ) == "$0.00"


def test_zero_intervention(decision_app):
    for label in [
        "Timing A: days earlier",
        "Timing B: days earlier",
        "Reserve A (USD)",
        "Reserve B (USD)"
    ]:
        widget_by_label(
            decision_app.number_input,
            label
        ).set_value(0)

    submit_comparison(decision_app)

    assert metric_value(
        decision_app,
        "Baseline combined risk"
    ) == metric_value(
        decision_app,
        "Lowest modeled risk"
    )

    assert metric_value(
        decision_app,
        "Maximum risk reduction"
    ) == "0.00 pp"


def test_timing_only_intervention(decision_app):
    for label in [
        "Reserve A (USD)",
        "Reserve B (USD)"
    ]:
        widget_by_label(
            decision_app.number_input,
            label
        ).set_value(0)

    widget_by_label(
        decision_app.number_input,
        "Timing B: days earlier"
    ).set_value(7)

    submit_comparison(decision_app)

    assert metric_value(
        decision_app,
        "Lowest modeled risk"
    ) == "16.70%"


def test_currency_switching(decision_app):
    for profile in [
        "Japan (JPY)",
        "India (INR)",
        "South Korea (KRW)",
        "Taiwan (TWD)"
    ]:
        widget_by_label(
            decision_app.selectbox,
            "Home currency"
        ).set_value(profile)

        decision_app.run()
        assert_no_errors(decision_app)

        assert metric_value(
            decision_app,
            "Lowest modeled risk"
        ).endswith("%")
