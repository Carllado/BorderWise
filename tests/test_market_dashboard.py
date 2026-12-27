"""Market Intelligence dashboard acceptance tests."""

from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

import ui.market_intelligence as dashboard


ROOT = Path(__file__).resolve().parents[1]

START = date(2023, 1, 1)
END = date(2026, 12, 26)
LATEST = date(2026, 12, 18)


def make_indicator(
    series_id,
    name,
    currency,
    initial,
    latest,
):
    return SimpleNamespace(
        series_id=series_id,
        name=name,
        currency=currency,
        available=True,
        source="fresh_cache",
        latest_date=LATEST,
        latest_value=latest,
        valid_records=2,
        missing_records=0,
        rolling_volatility_history=(),
        history=(
            (START, initial),
            (LATEST, latest),
        ),
    )


def make_snapshot(amount=27000):
    fx = (
        make_indicator(
            "DEXTAUS", "Taiwan Dollar",
            "TWD", 30.71, 33.14
        ),
        make_indicator(
            "DEXJPUS", "Japanese Yen",
            "JPY", 130.83, 161.67
        ),
        make_indicator(
            "DEXINUS", "Indian Rupee",
            "INR", 82.86, 92.31
        ),
        make_indicator(
            "DEXKOUS", "Korean Won",
            "KRW", 1271.1, 1341.06
        ),
    )

    macro = (
        make_indicator(
            "FEDFUNDS", "Federal Funds Rate",
            None, 4.33, 3.88
        ),
        make_indicator(
            "CPIAUCSL", "US CPI",
            None, 300.42, 337.196
        ),
        make_indicator(
            "UNRATE", "US Unemployment",
            None, 3.5, 4.0
        ),
        make_indicator(
            "DGS10", "US Treasury Yield",
            None, 3.79, 5.02
        ),
    )

    return SimpleNamespace(
        start_date=START,
        end_date=END,
        usd_amount=amount,
        indicators=fx + macro,
        fx_indicators=fx,
        available_count=8,
    )


@pytest.fixture
def service(monkeypatch):
    service = Mock()

    service.build_snapshot.side_effect = (
        lambda start, end, usd_amount:
        make_snapshot(usd_amount)
    )

    monkeypatch.setattr(
        dashboard,
        "MarketIntelligence",
        lambda: service,
    )

    return service


@pytest.fixture
def app(service):
    return AppTest.from_file(
        str(ROOT / "demo_market_dashboard.py"),
        default_timeout=30,
    ).run()


def load(app):
    return app.button[0].click().run()


def metrics(app):
    return {
        item.label: item.value
        for item in app.metric
    }


def test_dashboard_launch(app):
    assert not app.exception


def test_dashboard_title(app):
    assert app.title[0].value == "Market Intelligence"


def test_initial_no_network_request(app, service):
    service.build_snapshot.assert_not_called()


def test_initial_instructions(app):
    assert any(
        "to begin" in item.value
        for item in app.info
    )


def test_load_snapshot(app, service):
    load(app)

    assert not app.exception

    service.build_snapshot.assert_called_once_with(
        "2023-01-01",
        "2026-12-26",
        usd_amount=27000.0,
    )


def test_indicator_availability(app):
    load(app)

    assert metrics(app)["Available indicators"] == "8/8"


def test_currency_count(app):
    load(app)

    assert metrics(app)["FX currencies"] == "4"


def test_currency_cards(app):
    load(app)

    result = metrics(app)

    assert result["TWD per USD"] == "33.14"
    assert result["JPY per USD"] == "161.67"
    assert result["INR per USD"] == "92.31"
    assert result["KRW per USD"] == "1,341.06"


def test_five_dashboard_tabs(app):
    load(app)

    assert [tab.label for tab in app.tabs] == [
        "Overview",
        "Currency Intelligence",
        "Funding Exposure",
        "Macroeconomics",
        "Data Quality",
    ]


def test_normalized_chart(app):
    load(app)

    assert len(app.get("plotly_chart")) == 3


def test_twd_funding_cost(app):
    load(app)

    assert metrics(app)[
        "TWD funding requirement"
    ] == "894,780.00 TWD"


def test_custom_funding_cost(app):
    app.number_input[0].set_value(30000)
    load(app)

    assert metrics(app)[
        "TWD funding requirement"
    ] == "994,200.00 TWD"


def test_provenance_table(app):
    load(app)

    assert len(app.dataframe) == 1
    assert len(app.dataframe[0].value) == 8


def test_invalid_date_range(app, service):
    app.date_input[0].set_value(
        date(2025, 1, 1)
    )

    app.date_input[1].set_value(
        date(2024, 1, 1)
    )

    load(app)

    assert any(
        "Start date must not exceed" in item.value
        for item in app.error
    )

    service.build_snapshot.assert_not_called()


def test_snapshot_preserved_on_rerun(app, service):
    load(app)
    app.run()

    assert not app.exception
    assert metrics(app)["Available indicators"] == "8/8"

    assert service.build_snapshot.call_count == 1


def test_retrieval_failure(app, service):
    service.build_snapshot.side_effect = RuntimeError(
        "Simulated retrieval failure"
    )

    load(app)

    assert not app.exception

    assert any(
        "Unable to prepare" in item.value
        for item in app.error
    )


def test_stale_cache_warning(app, service):
    snapshot = make_snapshot()
    snapshot.indicators[0].source = "stale_cache"

    service.build_snapshot.side_effect = None
    service.build_snapshot.return_value = snapshot

    load(app)

    assert metrics(app)["Older cached indicators"] == "1"

    assert any(
        "older cached data" in item.value
        for item in app.warning
    )


def test_partial_availability(app, service):
    snapshot = make_snapshot()
    snapshot.indicators[0].available = False
    snapshot.available_count = 7

    service.build_snapshot.side_effect = None
    service.build_snapshot.return_value = snapshot

    load(app)

    assert not app.exception
    assert metrics(app)["Available indicators"] == "7/8"
    assert metrics(app)["TWD per USD"] == "Unavailable"


def test_total_unavailability(app, service):
    snapshot = make_snapshot()

    for item in snapshot.indicators:
        item.available = False

    snapshot.available_count = 0

    service.build_snapshot.side_effect = None
    service.build_snapshot.return_value = snapshot

    load(app)

    assert not app.exception

    assert metrics(app)["Available indicators"] == "0/8"

    assert any(
        "No economic observations" in item.value
        for item in app.warning
    )


def test_integrated_navigation(service):
    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=120,
    ).run()

    assert not app.exception

    assert len(app.sidebar.radio[0].options) == 12

    app.sidebar.radio[0].set_value(
        "Market Intelligence"
    ).run()

    assert not app.exception

    assert any(
        item.value == "Market Intelligence"
        for item in app.title
    )

    service.build_snapshot.assert_not_called()


def test_return_to_customer_page(service):
    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=120,
    ).run()

    app.sidebar.radio[0].set_value(
        "Market Intelligence"
    ).run()

    app.sidebar.radio[0].set_value(
        "My Financial Plan"
    ).run()

    assert not app.exception
    assert app.title[0].value == "My Financial Plan"


def test_integrated_dashboard_load(service):
    app = AppTest.from_file(
        str(ROOT / "app.py"),
        default_timeout=120,
    ).run()

    app.sidebar.radio[0].set_value(
        "Market Intelligence"
    ).run()

    button = next(
        item for item in app.button
        if item.label == "Load Market Intelligence"
    )

    button.click().run()

    assert not app.exception
    assert metrics(app)["Available indicators"] == "8/8"

    service.build_snapshot.assert_called_once()


def test_currency_selector(app):
    load(app)

    selector = next(
        item for item in app.selectbox
        if item.label == "Select home currency"
    )

    assert selector.options == [
        "TWD", "JPY", "INR", "KRW"
    ]


def test_default_currency_rate(app):
    load(app)

    assert metrics(app)[
        "Latest reference rate"
    ] == "33.14"


def test_currency_switch(app, service):
    load(app)

    selector = next(
        item for item in app.selectbox
        if item.label == "Select home currency"
    )

    selector.set_value("JPY").run()

    assert not app.exception

    assert metrics(app)[
        "Latest reference rate"
    ] == "161.67"

    assert service.build_snapshot.call_count == 1


def test_currency_historical_change(app):
    load(app)

    assert metrics(app)[
        "Historical FX change"
    ] == "+7.91%"


def test_currency_minimum(app):
    load(app)

    assert metrics(app)[
        "Historical minimum"
    ] == "30.71"


def test_currency_maximum(app):
    load(app)

    assert metrics(app)[
        "Historical maximum"
    ] == "33.14"


def test_insufficient_rolling_volatility(app):
    load(app)

    assert any(
        "Insufficient observations" in item.value
        for item in app.info
    )


def test_currency_download(app):
    load(app)

    assert len(app.get("download_button")) >= 1


def test_currency_partial_availability(app, service):
    snapshot = make_snapshot()

    snapshot.indicators[0].available = False
    snapshot.available_count = 7

    service.build_snapshot.side_effect = None
    service.build_snapshot.return_value = snapshot

    load(app)

    selector = next(
        item for item in app.selectbox
        if item.label == "Select home currency"
    )

    assert "TWD" not in selector.options

    assert not app.exception


def test_currency_rerun_without_retrieval(app, service):
    load(app)

    selector = next(
        item for item in app.selectbox
        if item.label == "Select home currency"
    )

    selector.set_value("KRW").run()
    app.run()

    assert metrics(app)[
        "Latest reference rate"
    ] == "1,341.06"

    assert service.build_snapshot.call_count == 1


def funding_widget(app, label):
    return next(
        item for item in app.number_input
        if item.label == label
    )


def test_funding_currency_selector(app):
    load(app)

    selector = next(
        item for item in app.selectbox
        if item.label == "Funding currency"
    )

    assert selector.options == [
        "TWD", "JPY", "INR", "KRW"
    ]


@pytest.mark.parametrize(
    "label,expected",
    [
        ("Latest total funding cost", "899,753.90 TWD"),
        ("Initial funding cost", "833,815.85 TWD"),
        ("Additional historical funding", "65,938.05 TWD"),
        ("Estimated transfer fees", "4,973.90 TWD"),
        ("Remaining savings", "100,246.10 TWD"),
    ],
)
def test_funding_reference_metrics(app, label, expected):
    load(app)
    assert metrics(app)[label] == expected


@pytest.mark.parametrize(
    "widget,value,label,expected",
    [
        (
            "Funding payment (USD)",
            30000.0,
            "Latest total funding cost",
            "999,671.00 TWD",
        ),
        (
            "Funding provider markup (%)",
            1.0,
            "Latest total funding cost",
            "904,227.80 TWD",
        ),
        (
            "Funding fixed fee (TWD)",
            0.0,
            "Latest total funding cost",
            "899,253.90 TWD",
        ),
        (
            "Available savings (TWD)",
            800000.0,
            "Remaining savings",
            "-99,753.90 TWD",
        ),
    ],
)
def test_funding_input_changes(
    app, service, widget, value, label, expected
):
    load(app)

    funding_widget(app, widget).set_value(value).run()

    assert not app.exception
    assert metrics(app)[label] == expected
    assert service.build_snapshot.call_count == 1


def test_funding_currency_switch(app, service):
    load(app)

    selector = next(
        item for item in app.selectbox
        if item.label == "Funding currency"
    )

    selector.set_value("JPY").run()

    assert not app.exception

    assert metrics(app)[
        "Latest total funding cost"
    ] == "4,386,915.45 JPY"

    assert service.build_snapshot.call_count == 1


def test_funding_sensitivity_table(app):
    load(app)

    assert any(
        len(table.value) == 7
        for table in app.table
    )


def test_funding_download_controls(app):
    load(app)

    labels = [
        item.proto.label
        for item in app.get("download_button")
    ]

    assert "Download historical funding costs (CSV)" in labels
    assert "Download funding sensitivity (CSV)" in labels


def test_funding_shortfall_warning(app):
    load(app)

    funding_widget(
        app, "Available savings (TWD)"
    ).set_value(800000.0).run()

    assert any(
        "Estimated funding shortfall" in item.value
        for item in app.warning
    )

    assert not app.exception
