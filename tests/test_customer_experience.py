"""BorderWise V13.4 customer experience tests."""

import pytest
from streamlit.testing.v1 import AppTest

from data.financial_profiles import default_financial_profile
from ui.customer_experience import (
    event_dataframe,
    parse_events,
)


def launch_dashboard():
    return AppTest.from_string(
        "from ui.customer_experience import "
        "render_customer_experience\n"
        "render_customer_experience()",
        default_timeout=120,
    ).run()


def find_widget(widgets, label):
    return next(
        widget for widget in widgets
        if widget.label == label
    )


def run_assessment(app):
    find_widget(
        app.button,
        "Run personalized assessment"
    ).click().run()

    assert not app.exception
    return app


def metrics(app):
    return {
        item.label: item.value
        for item in app.metric
    }


def test_dashboard_launch():
    app = launch_dashboard()
    assert not app.exception


def test_dashboard_title():
    app = launch_dashboard()
    assert app.title[0].value == "My Financial Plan"


def test_four_customer_sections():
    app = launch_dashboard()
    assert len(app.tabs) == 4


def test_six_demonstration_profiles():
    app = launch_dashboard()

    selector = find_widget(
        app.selectbox,
        "Choose a starting profile"
    )

    assert len(selector.options) == 6


def test_default_resources():
    app = launch_dashboard()

    assert metrics(app)[
        "Resources before transfer costs"
    ] == "$42,500.00"


def test_default_obligations():
    app = launch_dashboard()

    assert metrics(app)[
        "Base education obligations"
    ] == "$33,300.00"


def test_default_buffer():
    app = launch_dashboard()

    assert metrics(app)[
        "Aggregate funding buffer"
    ] == "$9,200.00"


def test_schedule_round_trip():
    profile = default_financial_profile()

    events = parse_events(
        event_dataframe(profile),
        profile.exchange_rate,
        profile.markup_pct,
        profile.fixed_fee,
    )

    assert events == profile.normalized_events()


def test_incomplete_schedule_rejected():
    profile = default_financial_profile()
    frame = event_dataframe(profile)

    frame.loc[0, "Event"] = None

    with pytest.raises(ValueError):
        parse_events(
            frame,
            profile.exchange_rate,
            profile.markup_pct,
            profile.fixed_fee,
        )


def test_reports_unavailable_before_assessment():
    app = launch_dashboard()
    assert len(app.get("download_button")) == 0


def test_deadline_sensitive_assessment():
    app = run_assessment(launch_dashboard())

    assert metrics(app)[
        "Modeled financial risk"
    ] == "66.50%"

    assert metrics(app)[
        "Maximum scheduled funding gap"
    ] == "$700.00"


def test_report_downloads():
    app = run_assessment(launch_dashboard())
    assert len(app.get("download_button")) == 3


def test_stale_result_invalidation():
    app = run_assessment(launch_dashboard())

    find_widget(
        app.number_input,
        "Accessible USD savings"
    ).set_value(6000.0).run()

    assert not app.exception
    assert len(app.get("download_button")) == 0


def test_resilient_customer():
    app = launch_dashboard()

    find_widget(
        app.selectbox,
        "Choose a starting profile"
    ).set_value("CUS-004").run()

    app = run_assessment(app)

    assert metrics(app)[
        "Modeled financial risk"
    ] == "0.00%"


def test_structurally_underfunded_customer():
    app = launch_dashboard()

    find_widget(
        app.selectbox,
        "Choose a starting profile"
    ).set_value("CUS-006").run()

    app = run_assessment(app)

    assert metrics(app)[
        "Structural funding gap"
    ] == "$10,123.53"

    assert metrics(app)[
        "Modeled financial risk"
    ] == "100.00%"


def test_reset_financial_plan():
    app = run_assessment(launch_dashboard())

    find_widget(
        app.button,
        "Reset financial plan"
    ).click().run()

    assert not app.exception
    assert len(app.get("download_button")) == 0

    assert metrics(app)[
        "Resources before transfer costs"
    ] == "$42,500.00"


# V13.4 MAIN APPLICATION INTEGRATION

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def launch_main_app():
    return AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=120,
    ).run()


def test_main_default_customer_page():
    app = launch_main_app()

    assert not app.exception
    assert app.sidebar.radio[0].value == "My Financial Plan"
    assert app.title[0].value == "My Financial Plan"


def test_main_navigation():
    app = launch_main_app()

    assert not app.exception
    assert len(app.sidebar.radio[0].options) == 12

    assert app.sidebar.radio[0].options == [
        "My Financial Plan",
        "Overview",
        "Market Intelligence",
        "Currency Risk Lab",
        "Cash Flow Planner",
        "Risk Intelligence",
        "Decision Intelligence",
        "Macroeconomic Intelligence",
        "Education Investment Intelligence",
        "Capital Optimization Intelligence",
        "Education Financing Intelligence",
        "Methodology",
    ]


def test_main_customer_sections():
    app = launch_main_app()

    assert not app.exception
    assert len(app.tabs) == 4

    assert metrics(app)[
        "Resources before transfer costs"
    ] == "$42,500.00"


def test_main_personalized_assessment():
    app = run_assessment(launch_main_app())

    assert metrics(app)[
        "Modeled financial risk"
    ] == "66.50%"


def test_main_report_downloads():
    app = run_assessment(launch_main_app())

    assert len(app.get("download_button")) == 3


def test_main_overview_preserved():
    app = launch_main_app()

    app.sidebar.radio[0].set_value("Overview").run()

    assert not app.exception

    assert any(
        title.value == "Financial overview"
        for title in app.title
    )

    assert any(
        "Start here | My Financial Plan" in item.value
        for item in app.markdown
    )


def test_main_customer_methodology():
    app = launch_main_app()

    app.sidebar.radio[0].set_value("Methodology").run()

    assert not app.exception

    content = "\n".join(
        item.value for item in app.markdown
    )

    assert "M26 | Unified customer financial profile" in content
    assert "M27 | Personalized financial assessment" in content
    assert "M28 | Portable financial intelligence reports" in content
    assert "M29 | Unified customer experience" in content

    assert any(
        "BorderWise V13.4" in item.value
        for item in app.caption
    )
