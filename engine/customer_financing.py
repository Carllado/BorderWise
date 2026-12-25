"""BorderWise V12.3 customer financing intelligence."""

from dataclasses import replace

from data.customer_profiles import customer_portfolio

from engine.capital_allocation import (
    structural_funding_assessment
)

from engine.loan_math import LoanTerms

from engine.education_financing import (
    RepaymentProfile,
    assess_financing,
    size_loan_for_funding,
    financing_stress_test
)


def financing_alternatives():

    base = LoanTerms(
        principal=0,
        annual_rate=0.06,
        repayment_months=120,
        origination_fee_pct=2
    )

    return [
        ("FIN-000", "No borrowing", base),
        ("FIN-001", "Standard loan", base),

        ("FIN-002", "Lower-rate loan",
         replace(base, annual_rate=0.04)),

        ("FIN-003", "Higher-rate loan",
         replace(base, annual_rate=0.08)),

        ("FIN-004", "Extended repayment",
         replace(base, repayment_months=240)),

        ("FIN-005", "Capitalized grace",
         replace(
             base,
             grace_months=24,
             grace_mode="capitalized"
         )),

        ("FIN-006", "Interest-only grace",
         replace(
             base,
             grace_months=24,
             grace_mode="interest_only"
         )),

        ("FIN-007", "Accelerated repayment",
         replace(
             base,
             extra_monthly_payment=100
         ))
    ]


def evaluate_customer_financing(
    customer,
    salaries=(30000, 45000, 60000, 80000),
    repayment_profile=None
):

    profile = (
        repayment_profile or RepaymentProfile()
    )

    salaries = tuple(salaries)

    if not salaries:
        raise ValueError("Income scenarios required.")

    if len(set(salaries)) != len(salaries):
        raise ValueError("Duplicate income scenarios.")

    config = customer["config"]

    structural = structural_funding_assessment(
        customer["initial_home"],
        customer["initial_usd"],
        customer["events"],
        fx_mean_pct=config.fx_mean_pct,
        additional_usd=config.additional_usd
    )

    gap = structural["structural_gap_lower_bound"]

    if gap is None:
        raise ValueError(
            "Structural funding gap undetermined."
        )

    rows = []
    stress_rows = []

    for salary in salaries:

        income_profile = replace(
            profile,
            annual_gross_income=salary
        )

        for financing_id, name, template in (
            financing_alternatives()
        ):

            terms = template

            if financing_id == "FIN-000" or gap == 0:

                terms = replace(
                    template,
                    principal=0,
                    extra_monthly_payment=0
                )

            else:

                terms = size_loan_for_funding(
                    gap,
                    template
                )

            result = assess_financing(
                gap,
                terms,
                income_profile
            )

            stresses = financing_stress_test(
                gap,
                terms,
                income_profile
            )

            passed = sum(
                row["affordable"]
                and row["funding_sufficient"]
                for row in stresses
            )

            row = {
                "customer_id":
                    customer["customer_id"],
                "customer":
                    customer["name"],
                "currency":
                    customer["currency"],
                "financing_id":
                    financing_id,
                "financing":
                    name,
                "annual_income":
                    salary,
                "structural_gap_lower_bound":
                    gap,
                "structural_deficit":
                    structural["structural_deficit"],
                "borrowing_required":
                    gap > 1e-8,
                "annual_rate":
                    terms.annual_rate,
                "repayment_months":
                    terms.repayment_months,
                "grace_months":
                    terms.grace_months,
                "gross_principal":
                    result["gross_principal"],
                "net_proceeds":
                    result["net_proceeds"],
                "remaining_funding_gap":
                    result["remaining_funding_gap"],
                "monthly_payment":
                    result["required_monthly_payment"],
                "peak_monthly_payment":
                    result["peak_monthly_payment"],
                "monthly_surplus":
                    result["monthly_surplus"],
                "debt_to_income":
                    result["debt_to_income"],
                "maximum_affordable_net_funding":
                    result[
                        "maximum_affordable_net_funding"
                    ],
                "total_financing_cost":
                    result["total_financing_cost"],
                "total_repayment":
                    result["total_repayment"],
                "affordable":
                    result["affordable"],
                "funding_sufficient":
                    result["funding_sufficient"],
                "targets_met":
                    result["affordable"]
                    and result["funding_sufficient"],
                "stress_scenarios":
                    len(stresses),
                "stress_scenarios_passed":
                    passed,
                "resilience_score":
                    100 * passed / len(stresses),
                "status":
                    result["status"]
            }

            rows.append(row)

            for stress in stresses:

                stress_rows.append({
                    "customer_id":
                        customer["customer_id"],
                    "financing_id":
                        financing_id,
                    "annual_income":
                        salary,
                    **stress
                })

    selections = []

    for salary in salaries:

        candidates = [
            row for row in rows
            if row["annual_income"] == salary
            and row["targets_met"]
        ]

        # Avoid selecting unnecessary borrowing.
        if gap <= 1e-8:

            candidates = [
                row for row in candidates
                if row["financing_id"] == "FIN-000"
            ]

        selected = min(
            candidates,
            key=lambda row: (
                -row["resilience_score"],
                row["total_financing_cost"],
                row["peak_monthly_payment"],
                row["financing_id"]
            ),
            default=None
        )

        selections.append({
            "customer_id":
                customer["customer_id"],
            "annual_income":
                salary,
            "feasible_alternative_found":
                selected is not None,
            "selected_financing":
                selected
        })

    return {
        "customer_id": customer["customer_id"],
        "name": customer["name"],
        "currency": customer["currency"],
        "structural_assessment": structural,
        "combination_count": len(rows),
        "evaluation_count": len(stress_rows),
        "rows": rows,
        "stress_rows": stress_rows,
        "selections": selections
    }


def evaluate_financing_portfolio(
    customers=None,
    salaries=(30000, 45000, 60000, 80000),
    repayment_profile=None
):

    customers = list(
        customer_portfolio()
        if customers is None
        else customers
    )

    salaries = tuple(salaries)

    if not customers:
        raise ValueError("Customer portfolio is empty.")

    ids = [
        customer["customer_id"]
        for customer in customers
    ]

    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate customer IDs.")

    results = [
        evaluate_customer_financing(
            customer,
            salaries,
            repayment_profile
        )
        for customer in customers
    ]

    rows = [
        row
        for result in results
        for row in result["rows"]
    ]

    stress_rows = [
        row
        for result in results
        for row in result["stress_rows"]
    ]

    selections = [
        row
        for result in results
        for row in result["selections"]
    ]

    return {
        "customer_count": len(customers),
        "income_scenario_count": len(salaries),
        "financing_alternative_count":
            len(financing_alternatives()),
        "combination_count": len(rows),
        "evaluation_count": len(stress_rows),
        "structurally_underfunded_customers": sum(
            result["structural_assessment"][
                "structural_deficit"
            ]
            for result in results
        ),
        "baseline_feasible_combinations": sum(
            row["targets_met"] for row in rows
        ),
        "fully_resilient_combinations": sum(
            row["resilience_score"] == 100
            for row in rows
        ),
        "customer_income_cases": len(selections),
        "cases_with_feasible_alternative": sum(
            row["feasible_alternative_found"]
            for row in selections
        ),
        "customers": results,
        "rows": rows,
        "stress_rows": stress_rows,
        "selections": selections
    }
