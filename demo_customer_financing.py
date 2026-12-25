"""BorderWise V12.3 customer financing research."""

import csv
import json

from pathlib import Path
from time import perf_counter

from engine.customer_financing import (
    evaluate_financing_portfolio
)


print("=" * 90)
print("BORDERWISE V12.3")
print("Customer Education Financing Laboratory")
print("=" * 90)

start = perf_counter()

result = evaluate_financing_portfolio()

elapsed = perf_counter() - start

print("\n[PORTFOLIO SUMMARY]")

for key, value in result.items():

    if not isinstance(value, (dict, list)):

        print(f"{key:<44} {value}")

print(f"{'execution_seconds':<44} {elapsed:.3f}")


print("\n[STRUCTURAL FUNDING ASSESSMENT]")

for customer in result["customers"]:

    assessment = customer["structural_assessment"]

    gap = assessment["structural_gap_lower_bound"]

    print(
        f"{customer['customer_id']} | "
        f"{customer['name']:<35} | "
        f"Minimum gap ${gap:>10,.2f}"
    )


print("\n[CUS-006 FINANCING COMPARISON: $60,000 INCOME]")

print(
    f"{'Financing':<26}"
    f"{'Payment':>12}"
    f"{'Cost':>12}"
    f"{'Surplus':>12}"
    f"{'Resilience':>12}"
    f"{'Feasible':>12}"
)

for row in result["rows"]:

    if (
        row["customer_id"] != "CUS-006"
        or row["annual_income"] != 60000
    ):
        continue

    print(
        f"{row['financing']:<26}"
        f"{row['peak_monthly_payment']:>12,.2f}"
        f"{row['total_financing_cost']:>12,.2f}"
        f"{row['monthly_surplus']:>12,.2f}"
        f"{row['resilience_score']:>11.1f}%"
        f"{str(row['targets_met']):>12}"
    )


print("\n[CUS-006 INCOME AND FINANCING SELECTION]")

for selection in result["selections"]:

    if selection["customer_id"] != "CUS-006":
        continue

    salary = selection["annual_income"]
    row = selection["selected_financing"]

    if row is None:

        print(
            f"Income ${salary:>8,} | "
            "No feasible alternative"
        )

    else:

        print(
            f"Income ${salary:>8,} | "
            f"{row['financing']:<24} | "
            f"Payment "
            f"${row['peak_monthly_payment']:,.2f} | "
            f"Resilience "
            f"{row['resilience_score']:.1f}%"
        )


folder = Path("docs/validation/v12_3")

folder.mkdir(parents=True, exist_ok=True)


def export_csv(filename, rows):

    if not rows:
        raise ValueError("Cannot export empty dataset.")

    path = folder / filename

    fields = list(
        dict.fromkeys(
            key
            for row in rows
            for key in row
        )
    )

    with path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            lineterminator="\n"
        )

        writer.writeheader()
        writer.writerows(rows)

    return path


export_csv(
    "customer_financing_matrix.csv",
    result["rows"]
)

export_csv(
    "repayment_stress_matrix.csv",
    result["stress_rows"]
)


selection_rows = []

for selection in result["selections"]:

    selected = selection["selected_financing"]

    selection_rows.append({
        "customer_id":
            selection["customer_id"],
        "annual_income":
            selection["annual_income"],
        "feasible_alternative_found":
            selection["feasible_alternative_found"],
        "selected_financing":
            selected["financing"] if selected else None,
        "peak_monthly_payment":
            selected["peak_monthly_payment"]
            if selected else None,
        "total_financing_cost":
            selected["total_financing_cost"]
            if selected else None,
        "resilience_score":
            selected["resilience_score"]
            if selected else None
    })


export_csv(
    "financing_selection_summary.csv",
    selection_rows
)


report = {
    key: value
    for key, value in result.items()
    if not isinstance(value, list)
}

report["execution_seconds"] = elapsed

report["assumptions"] = {
    "synthetic_customers": True,
    "annual_income_scenarios":
        [30000, 45000, 60000, 80000],
    "effective_tax_rate": 0.20,
    "monthly_living_expenses": 2500,
    "existing_monthly_debt": 200,
    "monthly_savings_target": 500,
    "maximum_debt_to_income": 0.15,
    "origination_fee_pct": 2,
    "funding_gap_basis":
        "Optimistic structural funding lower bound",
    "lender_eligibility_assessed": False,
    "loan_disbursement_timing_assessed": False,
    "stress_probabilities_calibrated": False
}

report["structural_assessments"] = [
    {
        "customer_id": customer["customer_id"],
        **customer["structural_assessment"]
    }
    for customer in result["customers"]
]

report["selections"] = selection_rows

(folder / "validation_report.json").write_text(
    json.dumps(
        report,
        indent=2,
        allow_nan=False
    ) + "\n",
    encoding="utf-8"
)


assert result["customer_count"] == 6
assert result["combination_count"] == 192
assert result["evaluation_count"] == 1536
assert result["structurally_underfunded_customers"] == 1

print("\n[RESEARCH EXPORTS]")

for path in sorted(folder.iterdir()):

    print(
        f"{path.name:<40} "
        f"{path.stat().st_size:,} bytes"
    )

print("\n[PASS] Six synthetic customers evaluated.")
print("[PASS] 192 financing combinations evaluated.")
print("[PASS] 1,536 stress-condition evaluations complete.")
print("[PASS] Structural funding assessment reconciled.")
print("[PASS] Research datasets exported.")
