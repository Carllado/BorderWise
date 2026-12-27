"""EXP-V15-016: Validate actual Market Intelligence CSV payloads."""

import hashlib
import io
import json
import math
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import streamlit as st

from streamlit.testing.v1 import AppTest
from engine.market_intelligence import MarketIntelligence


OUTPUT = Path(
    ".economic_cache/experiments/EXP-V15-016"
)

OUTPUT.mkdir(parents=True, exist_ok=True)

START = "2023-01-01"
END = "2026-12-26"

captured = {}
results = []

EXPECTED_KEYS = {
    "market_currency_csv",
    "market_volatility_csv",
    "funding_history_csv",
    "funding_sensitivity_csv",
    "market_macro_history_csv",
    "market_macro_inflation_csv",
    "market_inflation_projection_csv",
    "market_data_quality_csv",
}


def check(name, condition):
    passed = bool(condition)

    results.append({
        "check": name,
        "passed": passed,
    })

    print(
        f"{'PASS' if passed else 'FAIL'} | {name}"
    )


def capture_download(*args, **kwargs):
    key = kwargs.get("key")

    if key in EXPECTED_KEYS:
        data = kwargs["data"]

        if isinstance(data, str):
            data = data.encode("utf-8")

        captured[key] = {
            "filename": kwargs["file_name"],
            "mime": kwargs["mime"],
            "data": data,
        }

    return False


def read_export(key):
    return pd.read_csv(
        io.BytesIO(captured[key]["data"])
    )


def close(actual, expected):
    return np.allclose(
        actual,
        expected,
        rtol=1e-9,
        atol=1e-7,
    )


def valid_dates(frame):
    dates = pd.to_datetime(
        frame["date"],
        errors="coerce",
    )

    return (
        dates.notna().all()
        and dates.is_monotonic_increasing
        and dates.is_unique
        and dates.between(START, END).all()
    )


print("=" * 70)
print("EXP-V15-016 | ACTUAL CSV PAYLOAD VALIDATION")
print("=" * 70)

with patch(
    "urllib.request.OpenerDirector.open",
    side_effect=RuntimeError(
        "Network disabled for validation"
    ),
):
    snapshot = MarketIntelligence().build_snapshot(
        START,
        END,
        usd_amount=27000,
    )

print(
    f"Available indicators: "
    f"{snapshot.available_count}/8"
)

if snapshot.available_count != 8:
    raise SystemExit(
        "Eight cached indicators are required. "
        "No financial validation was performed."
    )

app = AppTest.from_string(
    """
import streamlit as st

from engine.market_intelligence import MarketIntelligence
from ui.currency_intelligence import render_currency_intelligence
from ui.funding_exposure import render_funding_exposure
from ui.market_macroeconomics import render_market_macroeconomics
from ui.market_data_quality import render_market_data_quality

snapshot = MarketIntelligence().build_snapshot(
    "2023-01-01",
    "2026-12-26",
    usd_amount=27000,
)

render_currency_intelligence(snapshot)
render_funding_exposure(snapshot)
render_market_macroeconomics(snapshot)
render_market_data_quality(snapshot)
""",
    default_timeout=30,
)

with (
    patch.object(
        MarketIntelligence,
        "build_snapshot",
        return_value=snapshot,
    ),
    patch.object(
        st,
        "download_button",
        side_effect=capture_download,
    ),
):
    app.run()

check(
    "Streamlit interface has no exceptions",
    not app.exception,
)

check(
    "All eight CSV payloads captured",
    set(captured) == EXPECTED_KEYS,
)

if app.exception or set(captured) != EXPECTED_KEYS:
    print("Captured keys:", sorted(captured))

    for error in app.exception:
        print(error.message)

    raise SystemExit(
        "Capture incomplete. Numerical checks stopped."
    )


print("\n===== GENERAL EXPORT VALIDATION =====")

for key, item in captured.items():
    frame = read_export(key)

    check(
        f"{key}: CSV MIME type",
        item["mime"] == "text/csv",
    )

    check(
        f"{key}: nonempty records",
        len(frame) > 0,
    )

    check(
        f"{key}: unique column names",
        frame.columns.is_unique,
    )

    check(
        f"{key}: no accidental index column",
        not any(
            name.startswith("Unnamed:")
            for name in frame.columns
        ),
    )

    print(
        f"  Records: {len(frame)} | "
        f"Columns: {len(frame.columns)}"
    )


print("\n===== HISTORICAL FX VALIDATION =====")

fx = read_export("market_currency_csv")
twd = snapshot.get("DEXTAUS")

check("FX dates valid", valid_dates(fx))

check(
    "FX record count",
    len(fx) == len(twd.history),
)

check(
    "FX rates match source observations",
    close(
        fx["exchange_rate"],
        [value for _, value in twd.history],
    ),
)

check(
    "All FX rates positive",
    (fx["exchange_rate"] > 0).all(),
)


print("\n===== ROLLING VOLATILITY VALIDATION =====")

vol = read_export("market_volatility_csv")

check(
    "Volatility dates valid",
    valid_dates(vol),
)

expected_vol = (
    np.log(fx["exchange_rate"])
    .diff()
    .rolling(30)
    .std(ddof=1)
    * math.sqrt(252)
    * 100
).dropna()

check(
    "Volatility observation count",
    len(vol) == len(expected_vol),
)

check(
    "Volatility independently reproduced",
    close(
        vol["annualized_volatility_pct"],
        expected_vol.to_numpy(),
    ),
)


print("\n===== FUNDING HISTORY VALIDATION =====")

funding = read_export("funding_history_csv")

check(
    "Funding dates valid",
    valid_dates(funding),
)

check(
    "Funding history record count",
    len(funding) == len(fx),
)

base = funding["exchange_rate"] * 27000
markup = base * 0.005
total = base + markup + 500

check(
    "Base funding costs",
    close(funding["base_cost"], base),
)

check(
    "Provider markup costs",
    close(funding["markup_cost"], markup),
)

check(
    "Fixed fees",
    close(funding["fixed_fee"], 500),
)

check(
    "Total fees",
    close(funding["total_fees"], markup + 500),
)

check(
    "Total funding costs",
    close(funding["total_cost"], total),
)


print("\n===== FUNDING SENSITIVITY VALIDATION =====")

sensitivity = read_export(
    "funding_sensitivity_csv"
)

check(
    "Seven FX shock scenarios",
    sensitivity["shock_pct"].tolist()
    == [-10, -5, 0, 5, 10, 15, 20],
)

latest_rate = fx["exchange_rate"].iloc[-1]

stressed_rates = latest_rate * (
    1 + sensitivity["shock_pct"] / 100
)

expected_costs = (
    stressed_rates * 27000 * 1.005 + 500
)

check(
    "Stressed exchange rates",
    close(
        sensitivity["exchange_rate"],
        stressed_rates,
    ),
)

check(
    "Stressed funding costs",
    close(
        sensitivity["total_cost"],
        expected_costs,
    ),
)

check(
    "Savings buffers",
    close(
        sensitivity["buffer"],
        1000000 - expected_costs,
    ),
)

check(
    "Funding shortfalls",
    close(
        sensitivity["shortfall"],
        np.maximum(expected_costs - 1000000, 0),
    ),
)


print("\n===== MACROECONOMIC VALIDATION =====")

macro = read_export(
    "market_macro_history_csv"
)

fed = snapshot.get("FEDFUNDS")

check(
    "Macroeconomic dates valid",
    valid_dates(macro),
)

check(
    "Federal funds observations",
    close(
        macro["value"],
        [value for _, value in fed.history],
    ),
)


print("\n===== CPI INFLATION VALIDATION =====")

inflation = read_export(
    "market_macro_inflation_csv"
)

cpi = snapshot.get("CPIAUCSL")

monthly = {
    (day.year, day.month): value
    for day, value in cpi.history
}

expected_inflation = []

for day, value in cpi.history:
    previous = monthly.get(
        (day.year - 1, day.month)
    )

    if previous is not None:
        expected_inflation.append(
            (day, (value / previous - 1) * 100)
        )

check(
    "Inflation dates valid",
    valid_dates(inflation),
)

check(
    "Inflation record count",
    len(inflation) == len(expected_inflation),
)

check(
    "YoY inflation independently reproduced",
    close(
        inflation["inflation_pct"],
        [value for _, value in expected_inflation],
    ),
)


print("\n===== EDUCATION PROJECTION VALIDATION =====")

projection = read_export(
    "market_inflation_projection_csv"
)

assumption = next(
    item.value
    for item in app.number_input
    if item.label == "Assumed annual inflation (%)"
)

expected_projection = (
    33300 * (1 + assumption / 100)
    ** projection["Year"]
)

check(
    "Projection years",
    projection["Year"].tolist()
    == [0, 1, 2, 3, 4],
)

check(
    "Compound expense projections",
    close(
        projection["Projected expenses"],
        expected_projection,
    ),
)

check(
    "Zero-inflation baseline",
    close(
        projection["Zero-inflation baseline"],
        33300,
    ),
)

check(
    "Additional projected expenses",
    close(
        projection["Additional expenses"],
        expected_projection - 33300,
    ),
)


print("\n===== DATA QUALITY VALIDATION =====")

quality = read_export(
    "market_data_quality_csv"
)

check(
    "Eight unique economic indicators",
    len(quality) == 8
    and quality["Indicator"].nunique() == 8,
)

check(
    "Indicator identities match snapshot",
    set(quality["Indicator"])
    == {item.series_id for item in snapshot.indicators},
)

expected_completeness = (
    quality["Valid records"]
    / (
        quality["Valid records"]
        + quality["Missing records"]
    )
    * 100
)

check(
    "Per-indicator completeness",
    close(
        quality["Completeness (%)"],
        expected_completeness,
    ),
)

check(
    "Valid observation count reconciles",
    quality["Valid records"].sum()
    == sum(
        item.valid_records
        for item in snapshot.indicators
    ),
)

check(
    "Missing observation count reconciles",
    quality["Missing records"].sum()
    == sum(
        item.missing_records
        for item in snapshot.indicators
    ),
)

check(
    "Original FRED provenance links",
    all(
        row["Original source"]
        == "https://fred.stlouisfed.org/series/"
        + row["Indicator"]
        for _, row in quality.iterrows()
    ),
)


print("\n===== SAVE VALIDATION ARTIFACTS =====")

manifest = []

for key, item in captured.items():
    path = OUTPUT / Path(item["filename"]).name

    path.write_bytes(item["data"])

    manifest.append({
        "key": key,
        "filename": path.name,
        "records": len(read_export(key)),
        "bytes": len(item["data"]),
        "sha256": hashlib.sha256(
            item["data"]
        ).hexdigest(),
    })

    print(f"Saved: {path.name}")


passed = sum(
    result["passed"] for result in results
)

report = {
    "experiment": "EXP-V15-016",
    "historical_start": START,
    "historical_end": END,
    "checks": results,
    "passed": passed,
    "total": len(results),
    "exports": manifest,
}

(OUTPUT / "validation_report.json").write_text(
    json.dumps(report, indent=2)
)

print("\n" + "=" * 70)
print(f"RESULT: {passed}/{len(results)} checks passed")
print(f"Artifacts: {OUTPUT}")
print("=" * 70)

if passed != len(results):
    raise SystemExit(1)
