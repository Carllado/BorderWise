from pathlib import Path
from time import perf_counter

from data.financial_profiles import demo_financial_profiles
from engine.personalized_assessment import assess_customer
from engine.financial_report import (
    render_financial_report,
    export_assessment_json,
    export_cashflow_csv
)


started = perf_counter()

output = Path("docs/validation/v13_3")
output.mkdir(parents=True, exist_ok=True)

print("=" * 75)
print("BORDERWISE V13.3")
print("Personalized Financial Intelligence Reports")
print("=" * 75)

count = 0

for customer_id, profile in demo_financial_profiles().items():

    assessment = assess_customer(
        profile,
        simulations=1000,
        seed=42
    )

    files = {
        f"{customer_id}_report.html":
            render_financial_report(profile, assessment),

        f"{customer_id}_assessment.json":
            export_assessment_json(profile, assessment),

        f"{customer_id}_cashflow.csv":
            export_cashflow_csv(assessment)
    }

    print(f"\n[{customer_id}] {profile.name}")

    for filename, content in files.items():

        path = output / filename

        path.write_text(content, encoding="utf-8")

        print(f"  [PASS] {filename}: {path.stat().st_size:,} bytes")

        count += 1

assert count == 18

print("\n" + "=" * 75)
print(f"[PASS] {count} report artifacts generated.")
print(f"Execution time: {perf_counter() - started:.3f}s")
