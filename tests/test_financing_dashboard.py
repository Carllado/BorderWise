"""BorderWise V12.4 dashboard smoke tests."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from ui.financing_intelligence import REPORT_DIR


def launch_dashboard():

    app = AppTest.from_string(
        "from ui.financing_intelligence import "
        "render_financing_intelligence\n"
        "render_financing_intelligence()",
        default_timeout=30
    )

    return app.run()


def test_dashboard_launch():

    app = launch_dashboard()

    assert len(app.exception) == 0


def test_dashboard_title():

    app = launch_dashboard()

    assert any(
        item.value == "Education Financing Intelligence"
        for item in app.title
    )


def test_dashboard_tabs():

    app = launch_dashboard()

    assert len(app.tabs) == 4


def test_default_financing_metrics():

    app = launch_dashboard()

    metrics = {
        item.label: item.value
        for item in app.metric
    }

    assert metrics["Net funding"] == "$29,400.00"

    assert metrics["Required monthly payment"] == (
        "$333.06"
    )


def test_default_remaining_gap():

    app = launch_dashboard()

    assert any(
        "$600.00" in item.value
        for item in app.warning
    )


def test_research_metrics():

    app = launch_dashboard()

    metrics = {
        item.label: item.value
        for item in app.metric
    }

    assert metrics["Synthetic customers"] == "6"

    assert metrics["Financing combinations"] == "192"

    assert metrics["Stress evaluations"] == "1536"


def test_research_exports_exist():

    for name in [
        "validation_report.json",
        "customer_financing_matrix.csv",
        "repayment_stress_matrix.csv",
        "financing_selection_summary.csv"
    ]:

        assert (REPORT_DIR / name).is_file()


def test_research_path():

    assert isinstance(REPORT_DIR, Path)

    assert REPORT_DIR.name == "v12_3"


def test_zero_principal():

    app = launch_dashboard()

    for item in app.number_input:

        if item.label == "Gross loan principal (USD)":

            item.set_value(0.0)
            break

    for button in app.button:

        if button.label == "Evaluate education financing":

            button.click()
            break

    app.run()

    assert len(app.exception) == 0

    metrics = {
        item.label: item.value
        for item in app.metric
    }

    assert metrics["Net funding"] == "$0.00"


def test_auto_size_funding():

    app = launch_dashboard()

    for item in app.checkbox:

        if item.label == "Size principal to net funding gap":

            item.check()
            break

    for button in app.button:

        if button.label == "Evaluate education financing":

            button.click()
            break

    app.run()

    assert len(app.exception) == 0

    metrics = {
        item.label: item.value
        for item in app.metric
    }

    assert metrics["Net funding"] == "$30,000.00"


# V12.4 MAIN APPLICATION INTEGRATION

ROOT = Path(__file__).resolve().parents[1]


def launch_main_app(page):

    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=60
    ).run()

    app.sidebar.radio[0].set_value(page).run()

    return app


def test_main_navigation():

    app = launch_main_app("Overview")

    assert not app.exception

    assert len(app.sidebar.radio[0].options) == 10

    assert "Education Financing Intelligence" in (
        app.sidebar.radio[0].options
    )


def test_main_financing_page():

    app = launch_main_app(
        "Education Financing Intelligence"
    )

    assert not app.exception

    assert any(
        title.value == "Education Financing Intelligence"
        for title in app.title
    )

    assert len(app.tabs) == 4


def test_main_financing_metrics():

    app = launch_main_app(
        "Education Financing Intelligence"
    )

    assert not app.exception

    metrics = {
        item.label: item.value
        for item in app.metric
    }

    assert metrics["Net funding"] == "$29,400.00"

    assert metrics["Required monthly payment"] == (
        "$333.06"
    )

    assert metrics["Synthetic customers"] == "6"


def test_homepage_financing_guide():

    app = launch_main_app("Overview")

    assert not app.exception

    assert any(
        "08 | Education Financing Intelligence"
        in item.value
        for item in app.markdown
    )


def test_financing_methodology():

    app = launch_main_app("Methodology")

    assert not app.exception

    content = "\n".join(
        item.value for item in app.markdown
    )

    assert "M23 | Education loan mathematics" in content

    assert "M24 | Repayment affordability" in content

    assert "M25 | Customer financing laboratory" in content

    assert any(
        "BorderWise V12.4" in item.value
        for item in app.caption
    )
