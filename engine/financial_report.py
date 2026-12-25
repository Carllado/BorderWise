"""BorderWise V13.3 portable financial intelligence reports."""

import csv
import io
import json

from dataclasses import asdict
from html import escape


def money(value):
    return "N/A" if value is None else f"${value:,.2f}"


def percentage(value):
    return "N/A" if value is None else f"{value:.2%}"


def safe(value):
    return escape(str(value), quote=True)


def export_assessment_json(profile, assessment):

    payload = {
        "report_version": "13.3",
        "profile": asdict(profile),
        "assessment": assessment
    }

    return json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
        allow_nan=False
    )


def export_cashflow_csv(assessment):

    columns = [
        "date",
        "name",
        "kind",
        "amount",
        "exchange_rate",
        "home_change",
        "usd_change",
        "home_balance",
        "usd_balance",
        "fees",
        "shortfall",
        "status"
    ]

    output = io.StringIO()

    writer = csv.DictWriter(
        output,
        fieldnames=columns,
        extrasaction="ignore",
        lineterminator="\n"
    )

    writer.writeheader()

    for row in assessment["overview"]["cashflow"]["timeline"]:

        clean = dict(row)

        # Protect spreadsheet users from formula injection.
        for key in ("name", "kind", "status", "date"):

            value = clean.get(key)

            if isinstance(value, str) and value.lstrip().startswith(
                ("=", "+", "-", "@")
            ):
                clean[key] = "'" + value

        writer.writerow(clean)

    return output.getvalue()


def html_table(headers, rows):

    header = "".join(
        f"<th>{safe(value)}</th>"
        for value in headers
    )

    body = "".join(
        "<tr>" + "".join(
            f"<td>{safe(value)}</td>"
            for value in row
        ) + "</tr>"
        for row in rows
    )

    return (
        "<table><thead><tr>"
        + header
        + "</tr></thead><tbody>"
        + body
        + "</tbody></table>"
    )


def metric(label, value):

    return (
        '<div class="metric">'
        f'<div class="label">{safe(label)}</div>'
        f'<div class="value">{safe(value)}</div>'
        '</div>'
    )


def render_financial_report(profile, assessment):

    overview = assessment["overview"]
    risk = assessment["risk"]
    capital = assessment["capital"]
    attribution = assessment["attribution"]

    metrics = "".join([
        metric(
            "Aggregate resources",
            money(overview["aggregate_resources_usd"])
        ),
        metric(
            "Base education obligations",
            money(overview["base_expenses_usd"])
        ),
        metric(
            "Modeled financial risk",
            percentage(risk["financial_risk_probability"])
        ),
        metric(
            "Maximum scheduled liquidity gap",
            money(overview["maximum_shortfall_usd"])
        ),
        metric(
            "Structural funding deficit",
            money(overview["structural_gap_usd"])
        ),
        metric(
            "Risk classification",
            assessment["risk_class"]
        )
    ])

    assumptions = html_table(
        ["Financial assumption", "Value"],
        [
            ("Home currency", profile.currency),
            ("Home currency per USD", profile.exchange_rate),
            ("Initial home savings",
             f"{profile.initial_home:,.2f} {profile.currency}"),
            ("Initial USD", money(profile.initial_usd)),
            ("Transfer markup", f"{profile.markup_pct:.2f}%"),
            ("Fixed transfer fee",
             f"{profile.fixed_fee:,.2f} {profile.currency}"),
            ("Minimum home reserve",
             f"{profile.minimum_home_reserve:,.2f} {profile.currency}"),
            ("Maximum external USD",
             money(profile.maximum_external_usd)),
            ("FX shock mean",
             f"{profile.risk_config.fx_mean_pct:.2f}%"),
            ("FX shock standard deviation",
             f"{profile.risk_config.fx_std_pct:.2f}%"),
            ("Emergency probability",
             percentage(profile.risk_config.emergency_probability)),
            ("Emergency severity range",
             f"{money(profile.risk_config.emergency_min)} to "
             f"{money(profile.risk_config.emergency_max)}"),
            ("Emergency severity mode",
             money(profile.risk_config.emergency_mode)),
            ("Maximum transfer delay",
             f"{profile.risk_config.max_transfer_delay} days"),
            ("Simulation count", assessment["simulations"]),
            ("Random seed", assessment["seed"])
        ]
    )

    liquidity = html_table(
        ["Liquidity measure", "Result"],
        [
            ("First projected shortfall",
             overview["first_shortfall_date"] or "None"),
            ("Ending USD balance",
             money(overview["ending_usd"])),
            ("Ending home balance",
             f"{overview['ending_home']:,.2f} {profile.currency}"),
            ("Transfer fees",
             f"{overview['transfer_fees_home']:,.2f} {profile.currency}"),
            ("Failed transfers", overview["failed_transfers"]),
            ("Deterministic status", overview["status"])
        ]
    )

    risk_table = html_table(
        ["Risk measure", "Result"],
        [
            ("Financial risk probability",
             percentage(risk["financial_risk_probability"])),
            ("Funding shortfall probability",
             percentage(risk["shortfall_probability"])),
            ("Transfer failure probability",
             percentage(risk["transfer_failure_probability"])),
            ("Expected funding gap",
             money(risk["expected_funding_gap"])),
            ("95% funding-gap VaR", money(risk["var95"])),
            ("95% funding-gap CVaR", money(risk["cvar95"])),
            ("Dominant modeled factor",
             attribution["dominant_factor"] or "None identified")
        ]
    )

    fx_table = html_table(
        ["FX shock", "Maximum funding gap", "Failed transfers", "Status"],
        [
            (
                f"{row['shock_pct']:+.1f}%",
                money(row["maximum_shortfall"]),
                row["failed_transfers"],
                row["status"]
            )
            for row in assessment["fx_stress"]
        ]
    )

    baseline = capital["baseline"]
    lowest = capital["lowest_risk_strategy"]
    qualifying = capital["minimum_funding_strategy"]

    strategy_rows = []

    for label, candidate in [
        ("Baseline", baseline),
        ("Lowest evaluated risk", lowest),
        ("Target-compliant alternative", qualifying)
    ]:

        if candidate is None:
            continue

        strategy_rows.append([
            label,
            money(candidate["converted_usd"]),
            money(candidate["external_usd"]),
            candidate["advance_days"],
            percentage(candidate["financial_risk_probability"]),
            percentage(candidate["reserve_breach_probability"])
        ])

    strategy_table = html_table(
        [
            "Strategy",
            "Convert existing savings",
            "External USD",
            "Advance days",
            "Financial risk",
            "Reserve breach"
        ],
        strategy_rows
    )

    strategy_status = (
        "At least one evaluated strategy satisfies both targets."
        if capital["target_achievable"]
        else "No evaluated strategy satisfies both targets."
    )

    actions = "".join(
        "<div class='action'>"
        f"<strong>{safe(action['priority'])} | "
        f"{safe(action['title'])}</strong>"
        f"<p>{safe(action['description'])}</p>"
        + (
            f"<p>Modeled amount: {safe(money(action['amount_usd']))}</p>"
            if "amount_usd" in action else ""
        )
        + (
            f"<p>First shortfall: {safe(action['date'])}</p>"
            if action.get("date") else ""
        )
        + "</div>"
        for action in assessment["action_plan"]
    )

    limitations = "".join(
        f"<li>{safe(item)}</li>"
        for item in assessment["limitations"]
    )

    financing = assessment["financing_requirement"]

    financing_table = html_table(
        ["Financing measure", "Result"],
        [
            ("Minimum structural gap",
             money(financing["minimum_structural_gap_usd"])),
            ("Repayment affordability assessed",
             "Yes" if financing["repayment_affordability_assessed"]
             else "No"),
            ("Loan proceeds included",
             "Yes" if financing["loan_proceeds_included"]
             else "No")
        ]
    )

    timeline = html_table(
        ["Date", "Event", "USD balance", "Home balance", "Funding gap"],
        [
            (
                row["date"],
                row["name"],
                money(row["usd_balance"]),
                f"{row['home_balance']:,.2f}",
                money(row["shortfall"])
            )
            for row in overview["cashflow"]["timeline"]
        ]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BorderWise Financial Intelligence Report</title>
<style>
* {{ box-sizing: border-box; }}
body {{
    margin: 0;
    background: #f1f5f9;
    color: #14243b;
    font: 15px/1.6 system-ui, sans-serif;
}}
main {{
    max-width: 1000px;
    margin: 24px auto;
    background: white;
    padding: 36px;
}}
header {{
    background: #10243c;
    color: white;
    padding: 28px;
    border-radius: 10px;
}}
.brand {{
    font-size: 28px;
    font-weight: 750;
}}
.eyebrow {{
    color: #bfdbfe;
    font-size: 11px;
    letter-spacing: 2px;
}}
h1 {{ font-size: 26px; line-height: 1.3; }}
h2 {{
    font-size: 19px;
    margin-top: 34px;
    padding-bottom: 8px;
    border-bottom: 2px solid #dbeafe;
}}
.metrics {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
}}
.metric {{
    padding: 18px;
    background: #f1f5f9;
    border-radius: 8px;
}}
.label {{ font-size: 12px; color: #64748b; }}
.value {{ font-size: 25px; font-weight: 700; }}
table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
    margin: 12px 0;
}}
th, td {{
    padding: 10px;
    border-bottom: 1px solid #e2e8f0;
    text-align: left;
    overflow-wrap: anywhere;
}}
th {{ background: #eaf0f7; }}
.action {{
    padding: 12px 16px;
    margin: 12px 0;
    border-left: 3px solid #2563eb;
    background: #f8fafc;
}}
.note {{
    font-size: 13px;
    color: #475569;
}}
footer {{
    margin-top: 36px;
    border-top: 1px solid #cbd5e1;
    padding-top: 16px;
    font-size: 12px;
    color: #64748b;
}}
@media(max-width: 600px) {{
    main {{ padding: 16px; margin: 0; }}
    .value {{ font-size: 20px; }}
    th, td {{ padding: 6px; }}
}}
@media print {{
    body {{ background: white; }}
    main {{ margin: 0; padding: 0; max-width: none; }}
    header, .metric, th {{
        print-color-adjust: exact;
        -webkit-print-color-adjust: exact;
    }}
    h2 {{ break-after: avoid; }}
    tr, .metric, .action {{ break-inside: avoid; }}
    thead {{ display: table-header-group; }}
}}
</style>
</head>
<body>
<main>
<header>
    <div class="brand">BorderWise</div>
    <div class="eyebrow">CROSS-BORDER FINANCIAL INTELLIGENCE</div>
    <h1>Personalized Financial Intelligence Report</h1>
    <p>{safe(profile.name)}<br>
    {safe(profile.institution or "Institution not specified")}<br>
    {safe(profile.start_date)} to {safe(profile.end_date)}</p>
</header>

<h2>01 | Executive financial summary</h2>
<div class="metrics">{metrics}</div>
<p class="note">
Aggregate resources are valued before transfer costs.
Funding coverage does not guarantee payment-date liquidity.
</p>

<h2>02 | Household assumptions</h2>
{assumptions}

<h2>03 | Liquidity assessment</h2>
{liquidity}

<h2>04 | Quantitative financial risk</h2>
{risk_table}
<p class="note">
Risk probabilities are simulated frequencies, not observed
real-world probabilities. VaR represents a modeled funding-gap
percentile; CVaR represents the average of the worst tail.
</p>

<h2>05 | Currency stress scenarios</h2>
{fx_table}

<h2>06 | Capital strategy evaluation</h2>
<p><strong>{safe(strategy_status)}</strong></p>
<p>Financial risk target:
{safe(percentage(capital["risk_target"]))}.
Reserve breach limit:
{safe(percentage(capital["reserve_breach_limit"]))}.</p>
{strategy_table}
<p class="note">
Lowest-risk strategies may violate reserve constraints.
Only target-compliant alternatives satisfy both modeled limits.
</p>

<h2>07 | Financing requirement</h2>
{financing_table}
<p class="note">
The structural gap is a lower-bound estimate, not a loan
recommendation or complete borrowing requirement.
</p>

<h2>08 | Household action plan</h2>
{actions}

<h2>09 | Financial event schedule</h2>
<p class="note">
Negative projected USD balances represent unmet obligations,
not assumed access to bank overdrafts.
Home balances are denominated in {safe(profile.currency)}.
</p>
{timeline}

<h2>10 | Methodology and limitations</h2>
<ul>{limitations}</ul>
<p class="note">
This report provides educational decision support.
It does not guarantee funding, investment returns,
loan approval or future financial outcomes.
</p>

<footer>
BorderWise V13.3 | Global FinTech Challenge 2026<br>
Personal financial information — share only with intended recipients.
</footer>
</main>
</body>
</html>"""
