import csv
import io
import json

from dataclasses import replace

import pytest

from data.financial_profiles import (
    default_financial_profile,
    demo_financial_profiles
)
from engine.personalized_assessment import assess_customer
from engine.financial_report import (
    render_financial_report,
    export_assessment_json,
    export_cashflow_csv,
    money,
    percentage
)


@pytest.fixture(scope="module")
def profile():
    return default_financial_profile()


@pytest.fixture(scope="module")
def assessment(profile):
    return assess_customer(profile, simulations=1000, seed=42)


@pytest.fixture(scope="module")
def report(profile, assessment):
    return render_financial_report(profile, assessment)


def test_html_document(report):
    assert report.startswith("<!DOCTYPE html>")
    assert report.endswith("</html>")


def test_branding(report):
    assert "BorderWise V13.3" in report


def test_report_title(report):
    assert "Personalized Financial Intelligence Report" in report


def test_resources(report):
    assert "$42,500.00" in report


def test_obligations(report):
    assert "$33,300.00" in report


def test_liquidity_gap(report):
    assert "$700.00" in report


def test_financial_risk(report):
    assert "66.50%" in report


def test_lowest_risk(report):
    assert "58.50%" in report


def test_reserve_breach(report):
    assert "64.70%" in report


def test_no_false_strategy_claim(report):
    assert "No evaluated strategy satisfies both targets." in report


def test_shortfall_date(report):
    assert "2027-02-15" in report


def test_risk_driver(report):
    assert "Transfer delays" in report


def test_report_sections(report):
    for number in range(1, 11):
        assert f"{number:02d} |" in report


def test_print_styles(report):
    assert "@media print" in report


def test_offline_report(report):
    assert "<script" not in report
    assert "https://" not in report
    assert "http://" not in report


def test_html_escaping(profile, assessment):
    modified = replace(
        profile,
        name="<script>alert(1)</script>"
    )

    result = render_financial_report(modified, assessment)

    assert "<script>" not in result
    assert "&lt;script&gt;" in result


def test_json_version(profile, assessment):
    payload = json.loads(
        export_assessment_json(profile, assessment)
    )
    assert payload["report_version"] == "13.3"


def test_json_profile(profile, assessment):
    payload = json.loads(
        export_assessment_json(profile, assessment)
    )
    assert payload["profile"]["currency"] == "TWD"


def test_json_risk(profile, assessment):
    payload = json.loads(
        export_assessment_json(profile, assessment)
    )
    assert payload["assessment"]["risk"][
        "financial_risk_probability"
    ] == pytest.approx(0.665)


def test_json_reproducibility(profile, assessment):
    assert export_assessment_json(
        profile, assessment
    ) == export_assessment_json(
        profile, assessment
    )


def test_csv_event_count(assessment):
    rows = list(csv.DictReader(
        io.StringIO(export_cashflow_csv(assessment))
    ))

    assert len(rows) == len(
        assessment["overview"]["cashflow"]["timeline"]
    )


def test_csv_final_balance(assessment):
    rows = list(csv.DictReader(
        io.StringIO(export_cashflow_csv(assessment))
    ))

    assert float(rows[-1]["usd_balance"]) == pytest.approx(2200)


def test_csv_shortfall(assessment):
    rows = list(csv.DictReader(
        io.StringIO(export_cashflow_csv(assessment))
    ))

    assert max(
        float(row["shortfall"]) for row in rows
    ) == pytest.approx(700)


def test_csv_formula_protection():
    assessment = {
        "overview": {
            "cashflow": {
                "timeline": [
                    {"name": "=1+1"}
                ]
            }
        }
    }

    rows = list(csv.DictReader(
        io.StringIO(export_cashflow_csv(assessment))
    ))

    assert rows[0]["name"] == "'=1+1"


def test_structural_deficit_report():
    profile = demo_financial_profiles()["CUS-006"]

    assessment = assess_customer(
        profile,
        simulations=100
    )

    report = render_financial_report(profile, assessment)

    assert "$10,123.53" in report
    assert "Address aggregate funding deficit" in report


def test_resilient_customer_report():
    profile = demo_financial_profiles()["CUS-004"]

    assessment = assess_customer(
        profile,
        simulations=100
    )

    report = render_financial_report(profile, assessment)

    assert "At least one evaluated strategy satisfies both targets." in report


def test_money_format():
    assert money(1234.5) == "$1,234.50"


def test_missing_money():
    assert money(None) == "N/A"


def test_percentage_format():
    assert percentage(0.665) == "66.50%"


def test_missing_percentage():
    assert percentage(None) == "N/A"
