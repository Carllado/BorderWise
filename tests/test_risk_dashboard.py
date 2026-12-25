"""Automated acceptance tests for BorderWise V4.0."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def widget_by_label(widgets, label):
    return next(w for w in widgets if w.label == label)


def metric_value(app, label):
    return widget_by_label(app.metric, label).value


def assert_no_errors(app):
    assert len(app.exception) == 0


@pytest.fixture
def risk_app():
    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=30
    ).run()

    widget_by_label(
        app.radio,
        "Navigation"
    ).set_value("Risk Intelligence")

    app.run()
    assert_no_errors(app)

    return app


def submit_simulation(app):
    widget_by_label(
        app.button,
        "Run risk simulation"
    ).click()

    app.run()
    assert_no_errors(app)


def set_number(app, label, value):
    widget_by_label(
        app.number_input,
        label
    ).set_value(value)


def set_slider(app, label, value):
    widget_by_label(
        app.slider,
        label
    ).set_value(value)


def test_risk_page_loads(risk_app):
    assert any(
        title.value == "Risk Intelligence"
        for title in risk_app.title
    )


def test_default_risk_metrics(risk_app):
    assert metric_value(
        risk_app,
        "Liquidity shortage probability"
    ) == "69.36%"

    assert metric_value(
        risk_app,
        "Fully funded probability"
    ) == "30.64%"

    assert metric_value(
        risk_app,
        "Transfer failure probability"
    ) == "0.51%"


def test_default_p95_gap(risk_app):
    assert metric_value(
        risk_app,
        "P95 remaining liquidity gap"
    ) == "$23,500.00"


def test_deterministic_equivalence(risk_app):
    set_number(
        risk_app,
        "Mean FX shock (%)",
        0.0
    )

    set_number(
        risk_app,
        "FX standard deviation (%)",
        0.0
    )

    set_slider(
        risk_app,
        "Emergency probability (%)",
        100
    )

    set_slider(
        risk_app,
        "Maximum transfer delay (days)",
        0
    )

    for label in [
        "Minimum emergency cost ($)",
        "Most likely emergency cost ($)",
        "Maximum emergency cost ($)"
    ]:
        set_number(risk_app, label, 2500.0)

    submit_simulation(risk_app)

    assert metric_value(
        risk_app,
        "Liquidity shortage probability"
    ) == "100.00%"

    assert metric_value(
        risk_app,
        "P95 remaining liquidity gap"
    ) == "$700.00"


def test_fully_funded_scenario(risk_app):
    set_number(
        risk_app,
        "FX standard deviation (%)",
        0.0
    )

    set_slider(
        risk_app,
        "Emergency probability (%)",
        0
    )

    set_slider(
        risk_app,
        "Maximum transfer delay (days)",
        0
    )

    submit_simulation(risk_app)

    assert metric_value(
        risk_app,
        "Liquidity shortage probability"
    ) == "0.00%"

    assert metric_value(
        risk_app,
        "Fully funded probability"
    ) == "100.00%"


def test_reserve_mitigation(risk_app):
    set_number(
        risk_app,
        "Additional starting USD reserve",
        25000.0
    )

    submit_simulation(risk_app)

    assert metric_value(
        risk_app,
        "Liquidity shortage probability"
    ) == "0.00%"

    assert metric_value(
        risk_app,
        "P95 remaining liquidity gap"
    ) == "$0.00"

    assert metric_value(
        risk_app,
        "Transfer failure probability"
    ) == "0.51%"


def test_deterministic_sidebar_isolation(risk_app):
    before = metric_value(
        risk_app,
        "Liquidity shortage probability"
    )

    set_slider(
        risk_app,
        "Exchange-rate shock (%)",
        20
    )

    set_slider(
        risk_app,
        "First transfer delay (days)",
        15
    )

    set_number(
        risk_app,
        "Emergency expense (USD)",
        10000.0
    )

    risk_app.run()
    assert_no_errors(risk_app)

    assert metric_value(
        risk_app,
        "Liquidity shortage probability"
    ) == before


def test_currency_switching(risk_app):
    for profile in [
        "Japan (JPY)",
        "India (INR)",
        "South Korea (KRW)",
        "Taiwan (TWD)"
    ]:
        widget_by_label(
            risk_app.selectbox,
            "Home currency"
        ).set_value(profile)

        risk_app.run()
        assert_no_errors(risk_app)

        assert metric_value(
            risk_app,
            "Liquidity shortage probability"
        ).endswith("%")
