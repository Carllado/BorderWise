from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


def launch():
    app = AppTest.from_file(
        str(APP), default_timeout=60
    ).run()
    assert not app.exception
    return app


def test_default_onboarding():
    app = launch()

    mode = app.radio(key="bw_customer_onboarding_mode")

    assert mode.value == "Explore an example"
    assert len(mode.options) == 2

    assert any(
        "six fictional households" in item.value
        for item in app.info
    )


def test_personal_onboarding():
    app = launch()

    app.radio(
        key="bw_customer_onboarding_mode"
    ).set_value(
        "Customize my financial plan"
    ).run()

    assert not app.exception

    assert any(
        "replace its example values" in item.value
        for item in app.info
    )


def test_onboarding_preserves_financial_inputs():
    app = launch()

    app.number_input(
        key="bw_customer_CUS-001_usd"
    ).set_value(6000.0).run()

    app.radio(
        key="bw_customer_onboarding_mode"
    ).set_value(
        "Customize my financial plan"
    ).run()

    assert not app.exception

    assert app.number_input(
        key="bw_customer_CUS-001_usd"
    ).value == 6000.0

    assert app.selectbox(
        key="bw_customer_selected"
    ).value == "CUS-001"


def test_laboratory_settings_available():
    app = launch()

    assert any(
        item.label == "Laboratory settings"
        for item in app.expander
    )

    assert len(app.sidebar.radio[0].options) == 12
    assert len(app.tabs) == 4
