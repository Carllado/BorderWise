from pathlib import Path
from streamlit.testing.v1 import AppTest


def launch_app():
    app = AppTest.from_file(
        Path(__file__).resolve().parents[1] / "app.py",
        default_timeout=30
    )

    app.run()
    return app


def test_dashboard_loads():
    app = launch_app()

    assert not app.exception


def test_overview_metrics():
    app = launch_app()
    app.sidebar.radio[0].set_value("Overview").run()

    assert not app.exception

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert metrics["Maximum funding gap"] == "$700"
    assert metrics["Ending USD balance"] == "$2,200"
    assert metrics["Remaining home funding"] == (
        "TWD 137,720"
    )
    assert metrics["Failed transfers"] == "0"


def test_currency_risk_page():
    app = launch_app()

    app.sidebar.radio[0].set_value(
        "Currency Risk Lab"
    ).run()

    assert not app.exception

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert metrics["Total funding requirement"] == (
        "TWD 2,605,460"
    )


def test_cashflow_page():
    app = launch_app()

    app.sidebar.radio[0].set_value(
        "Cash Flow Planner"
    ).run()

    assert not app.exception


def test_methodology_page():
    app = launch_app()

    app.sidebar.radio[0].set_value(
        "Methodology"
    ).run()

    assert not app.exception


def test_currency_stress():
    app = launch_app()
    app.sidebar.radio[0].set_value("Overview").run()

    for slider in app.sidebar.slider:
        if slider.label == "Exchange-rate shock (%)":
            slider.set_value(15)
            break
    else:
        raise AssertionError("FX shock slider missing")

    app.run()

    assert not app.exception

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert metrics["Maximum funding gap"] == "$2,800"
    assert metrics["Failed transfers"] == "1"
