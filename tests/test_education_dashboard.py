"""V10.4 education dashboard acceptance tests."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


def load_education():

    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=60
    ).run()

    app.sidebar.radio[0].set_value(
        "Education Investment Intelligence"
    ).run()

    return app


@pytest.fixture(scope="module")
def education_app():

    return load_education()


def metrics(app):

    return {
        metric.label: metric.value
        for metric in app.metric
    }


def widget_by_label(widgets, label):

    return next(
        widget for widget in widgets
        if widget.label == label
    )


def test_page_loads(education_app):

    assert not education_app.exception


def test_navigation(education_app):

    assert len(
        education_app.sidebar.radio[0].options
    ) == 11


def test_title(education_app):

    assert any(
        title.value == "Education Investment Intelligence"
        for title in education_app.title
    )


def test_tabs(education_app):

    assert {
        "Pathway Comparison",
        "Investment Projection",
        "Financial Thresholds",
        "Sensitivity Laboratory"
    }.issubset({
        tab.label for tab in education_app.tabs
    })


def test_reference_npv(education_app):

    assert metrics(education_app)[
        "Highest modeled NPV"
    ] == "$196,141.24"


def test_reference_cost_savings(education_app):

    assert metrics(education_app)[
        "Transfer cost savings vs direct"
    ] == "$120,000.00"


def test_reference_irr(education_app):

    assert metrics(education_app)[
        "Highest-NPV pathway IRR"
    ] == "13.56%"


def test_reference_salary_threshold(education_app):

    assert metrics(education_app)[
        "Break-even annual earnings"
    ] == "$54,991.92"


def test_reference_employment_threshold(education_app):

    assert metrics(education_app)[
        "Break-even employment"
    ] == "68.74%"


def test_reference_matrix(education_app):

    values = metrics(education_app)

    assert values["Scenario combinations"] == "42"
    assert values["Nonnegative NPV scenarios"] == "17"
    assert values["Negative NPV scenarios"] == "25"


def test_projection_selection(education_app):

    widget_by_label(
        education_app.selectbox,
        "Projection pathway"
    ).set_value("Direct university").run()

    assert not education_app.exception

    assert metrics(education_app)[
        "Net education cost"
    ] == "$320,000.00"


def test_domestic_threshold(education_app):

    widget_by_label(
        education_app.selectbox,
        "Threshold pathway"
    ).set_value("Domestic university").run()

    assert not education_app.exception

    assert metrics(education_app)[
        "Break-even employment"
    ] == "Undefined"


def test_shared_assumptions():

    app = load_education()

    widget_by_label(
        app.slider,
        "Annual discount rate (%)"
    ).set_value(10.0)

    widget_by_label(
        app.button,
        "Evaluate education investments"
    ).click().run()

    assert not app.exception

    pathways, assumptions = app.session_state[
        "education_config"
    ]

    assert assumptions.discount_rate == 0.10
    assert len(pathways) == 3

    assert metrics(app)[
        "Highest modeled NPV"
    ] != "$196,141.24"


def test_invalid_matrix():

    app = load_education()

    widget_by_label(
        app.number_input,
        "Maximum matrix annual earnings"
    ).set_value(30000).run()

    assert not app.exception

    assert any(
        "Maximum earnings must exceed minimum"
        in warning.value
        for warning in app.warning
    )


def test_invalid_scholarship():

    app = load_education()

    app.number_input(
        key="edu_scholarship_1"
    ).set_value(100000.0)

    widget_by_label(
        app.button,
        "Evaluate education investments"
    ).click().run()

    assert not app.exception

    assert any(
        "Annual scholarships cannot exceed"
        in error.value
        for error in app.error
    )

    assert metrics(app)[
        "Highest modeled NPV"
    ] == "$196,141.24"
