from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_customer_quick_start():
    app_path = (
        Path(__file__).resolve().parents[1] / "app.py"
    )

    app = AppTest.from_file(
        str(app_path),
        default_timeout=60,
    ).run()

    assert not app.exception

    assert app.sidebar.radio[0].value == "My Financial Plan"
    assert len(app.sidebar.radio[0].options) == 12

    content = "\n".join(
        item.value for item in app.markdown
    )

    assert any(
        item.label == "Your financial plan in three steps"
        for item in app.expander
    )
    assert "Tell us about your household" in content
    assert "Understand your funding readiness" in content
    assert "Explore your alternatives" in content
    assert "Market Intelligence" in content
    assert "do not automatically" in content
