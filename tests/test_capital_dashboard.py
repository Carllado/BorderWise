"""BorderWise V11.4 dashboard validation."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]

REPORT = (
    ROOT / "docs" / "validation" / "v11_3"
    / "validation_report.json"
)


@pytest.fixture(scope="module")
def capital_app():

    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=60
    ).run()

    app.sidebar.radio[0].set_value(
        "Capital Optimization Intelligence"
    ).run()

    return app


@pytest.fixture(scope="module")
def research():
    return json.loads(REPORT.read_text())


def metrics(app):
    return {
        metric.label: metric.value
        for metric in app.metric
    }


def test_page_loads(capital_app):
    assert not capital_app.exception


def test_navigation(capital_app):
    assert len(capital_app.sidebar.radio[0].options) == 10


def test_title(capital_app):
    assert any(
        t.value == "Capital Optimization Intelligence"
        for t in capital_app.title
    )


def test_tabs(capital_app):
    assert {
        "Capital Allocation Lab",
        "Constrained Optimizer",
        "Efficient Strategies",
        "Customer Research Lab"
    }.issubset({
        tab.label for tab in capital_app.tabs
    })


def test_initial_home_balance(capital_app):
    assert metrics(capital_app)[
        "Remaining home savings"
    ] == "TWD 1,200,000.00"


def test_initial_usd_balance(capital_app):
    assert metrics(capital_app)[
        "Accessible USD liquidity"
    ] == "$5,000.00"


def test_baseline_conversion_fee(capital_app):
    assert metrics(capital_app)[
        "Immediate conversion fees"
    ] == "$0.00"


def test_reference_wealth(capital_app):
    assert metrics(capital_app)[
        "Reference wealth before"
    ] == "$42,500.00"


def test_research_customers(capital_app):
    assert metrics(capital_app)[
        "Synthetic customers"
    ] == "6"


def test_research_trajectories(capital_app):
    assert metrics(capital_app)[
        "Research trajectories"
    ] == "576,000"


def test_research_candidates(capital_app):
    assert metrics(capital_app)[
        "Candidate allocations"
    ] == "576"


def test_research_target_count(capital_app):
    assert metrics(capital_app)[
        "Customers meeting both targets"
    ] == "2/6"


def test_research_accounting(research):
    assert research["reported_trajectories"] == (
        research["feasible_count"]
        * research["simulations_per_candidate"]
    )


def test_research_qualifying_count(research):
    assert research["qualifying_count"] == 104


def test_research_structural_deficit(research):
    assert research["structurally_underfunded_customers"] == 1


def test_interactive_conversion():

    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=60
    ).run()

    app.sidebar.radio[0].set_value(
        "Capital Optimization Intelligence"
    ).run()

    widget = next(
        w for w in app.number_input
        if w.label == "Convert existing savings (USD)"
    )

    widget.set_value(2500.0).run()

    assert not app.exception

    values = metrics(app)

    assert values["Remaining home savings"] == (
        "TWD 1,119,100.00"
    )

    assert values["Accessible USD liquidity"] == "$7,500.00"

    assert values["Immediate conversion fees"] == "$28.12"


def test_optimizer_submission():

    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=90
    ).run()

    app.sidebar.radio[0].set_value(
        "Capital Optimization Intelligence"
    ).run()

    button = next(
        b for b in app.button
        if b.label == "Run capital optimization"
    )

    button.click().run(timeout=90)

    assert not app.exception

    assert metrics(app)["Candidates"] == "27"

    assert metrics(app)["Trajectories"] == "27,000"
