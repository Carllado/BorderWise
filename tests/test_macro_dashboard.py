"""V9.4 macroeconomic dashboard acceptance tests."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def macro_app():

    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=60
    ).run()

    app.sidebar.radio[0].set_value(
        "Macroeconomic Intelligence"
    ).run()

    return app


def test_macro_page_loads(macro_app):
    assert not macro_app.exception


def test_macro_navigation(macro_app):
    assert len(macro_app.sidebar.radio[0].options) == 10


def test_macro_title(macro_app):
    assert any(
        title.value == "Macroeconomic Intelligence"
        for title in macro_app.title
    )


def test_macro_tabs(macro_app):
    labels = [tab.label for tab in macro_app.tabs]

    assert "Economic Scenario Lab" in labels
    assert "Economic Stress Comparison" in labels
    assert "Customer Macro Laboratory" in labels


def test_macro_custom_controls(macro_app):

    labels = [
        slider.label for slider in macro_app.slider
    ]

    assert "Currency depreciation (%)" in labels
    assert "Expense inflation (%)" in labels
    assert "Future funding reduction (%)" in labels
    assert "Banking disruption (days)" in labels


def test_macro_reports_exist():

    directory = (
        ROOT / "docs" / "validation" / "v9_3"
    )

    assert len(list(directory.glob("*.csv"))) == 6
    assert (directory / "validation_report.json").exists()


def test_custom_macro_simulation(macro_app):

    button = next(
        button for button in macro_app.button
        if button.label == "Run economic scenario"
    )

    button.click().run()

    assert not macro_app.exception

    metrics = {
        metric.label: metric.value
        for metric in macro_app.metric
    }

    assert metrics["Baseline risk"] == "69.36%"
    assert metrics["Stressed risk"] == "100.00%"


def test_standard_macro_simulation(macro_app):

    button = next(
        button for button in macro_app.button
        if button.label == "Run nine economic environments"
    )

    button.click().run()

    assert not macro_app.exception

    saved = macro_app.session_state[
        "macro_standard_result"
    ]

    assert len(saved["rows"]) == 9


def test_customer_heatmap_switch(macro_app):

    widget = next(
        widget for widget in macro_app.selectbox
        if widget.label == "Customer heatmap metric"
    )

    widget.set_value("cvar95").run()

    assert not macro_app.exception


def test_customer_selection(macro_app):

    widget = next(
        widget for widget in macro_app.selectbox
        if widget.label == "Select customer"
    )

    widget.set_value("CUS-006").run()

    assert not macro_app.exception
