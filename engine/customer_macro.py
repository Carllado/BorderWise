"""BorderWise V9.3 synthetic customer macro intelligence."""

from dataclasses import replace
from math import isfinite

from data.customer_profiles import customer_portfolio
from engine.macroeconomics import default_macro_scenarios
from engine.macro_stress import compare_macro_risk


def validate_threshold(threshold):

    if not isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError(
            "Risk threshold must be between 0 and 1"
        )


def evaluate_customer_macro(
    customer,
    simulations=10000,
    seed=42,
    risk_threshold=0.05
):

    validate_threshold(risk_threshold)

    config = replace(
        customer["config"],
        simulations=simulations,
        seed=seed
    )

    scenarios = default_macro_scenarios()

    rows = compare_macro_risk(
        customer["initial_home"],
        customer["initial_usd"],
        customer["events"],
        config=config,
        scenarios=scenarios,
        funding_event_names=customer.get(
            "funding_event_names", ()
        )
    )

    baseline = next(
        row for row in rows
        if row["scenario_id"] == "MAC-000"
    )

    worst = max(
        rows,
        key=lambda row: (
            row["financial_risk_probability"],
            row["expected_funding_gap"],
            row["cvar95"]
        )
    )

    worst_tail = max(
        rows,
        key=lambda row: row["cvar95"]
    )

    safe_count = sum(
        row["financial_risk_probability"]
        <= risk_threshold
        for row in rows
    )

    adverse_rows = [
        row for row in rows
        if row["scenario_id"] not in (
            "MAC-000", "MAC-008"
        )
    ]

    worst_adverse = max(
        adverse_rows,
        key=lambda row: (
            row["financial_risk_probability"],
            row["expected_funding_gap"],
            row["cvar95"]
        )
    )

    return {

        "customer_id": customer["customer_id"],
        "name": customer["name"],
        "currency": customer["currency"],

        "simulations": simulations,
        "seed": seed,

        "scenario_count": len(rows),

        "baseline_risk":
            baseline["financial_risk_probability"],

        "baseline_expected_gap":
            baseline["expected_funding_gap"],

        "baseline_cvar95":
            baseline["cvar95"],

        "worst_scenario":
            worst["scenario"],

        "worst_scenario_id":
            worst["scenario_id"],

        "worst_risk":
            worst["financial_risk_probability"],

        "worst_expected_gap":
            worst["expected_funding_gap"],

        "worst_adverse_scenario":
            worst_adverse["scenario"],

        "worst_adverse_risk":
            worst_adverse["financial_risk_probability"],

        "maximum_risk_increase_pp":
            max(row["risk_change_pp"] for row in rows),

        "maximum_expected_gap_increase":
            max(row["expected_gap_change"] for row in rows),

        "worst_tail_scenario":
            worst_tail["scenario"],

        "maximum_cvar95":
            worst_tail["cvar95"],

        "risk_threshold": risk_threshold,

        "safe_scenario_count": safe_count,

        "resilience_score":
            100 * safe_count / len(rows),

        "equal_weight_scenario_risk":
            sum(
                row["financial_risk_probability"]
                for row in rows
            ) / len(rows),

        "scenarios": rows
    }


def evaluate_macro_portfolio(
    customers=None,
    simulations=10000,
    seed=42,
    risk_threshold=0.05
):

    validate_threshold(risk_threshold)

    if customers is None:
        customers = customer_portfolio()

    customers = tuple(customers)

    if not customers:
        raise ValueError(
            "At least one customer is required"
        )

    ids = [
        customer["customer_id"]
        for customer in customers
    ]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate customer IDs")

    results = [
        evaluate_customer_macro(
            customer,
            simulations,
            seed,
            risk_threshold
        )
        for customer in customers
    ]

    matrix = []

    for customer in results:

        for scenario in customer["scenarios"]:

            matrix.append({

                "customer_id":
                    customer["customer_id"],

                "customer_name":
                    customer["name"],

                "currency":
                    customer["currency"],

                "scenario_id":
                    scenario["scenario_id"],

                "scenario":
                    scenario["scenario"],

                "financial_risk_probability":
                    scenario["financial_risk_probability"],

                "risk_change_pp":
                    scenario["risk_change_pp"],

                "expected_funding_gap":
                    scenario["expected_funding_gap"],

                "transfer_failure_probability":
                    scenario["transfer_failure_probability"],

                "var95":
                    scenario["var95"],

                "cvar95":
                    scenario["cvar95"],

                "affected_funding_events":
                    scenario["affected_funding_events"]
            })

    scenario_summary = []

    for scenario in default_macro_scenarios():

        rows = [
            row for row in matrix
            if row["scenario_id"] == scenario.scenario_id
        ]

        scenario_summary.append({

            "scenario_id": scenario.scenario_id,
            "scenario": scenario.name,

            "equal_weight_mean_risk":
                sum(
                    row["financial_risk_probability"]
                    for row in rows
                ) / len(rows),

            "equal_weight_mean_expected_gap":
                sum(
                    row["expected_funding_gap"]
                    for row in rows
                ) / len(rows),

            "equal_weight_mean_cvar95":
                sum(
                    row["cvar95"]
                    for row in rows
                ) / len(rows),

            "customers_above_threshold":
                sum(
                    row["financial_risk_probability"]
                    > risk_threshold
                    for row in rows
                ),

            "customers_with_all_draws_at_risk":
                sum(
                    row["financial_risk_probability"] == 1
                    for row in rows
                )
        })

    return {

        "customer_count": len(results),

        "scenario_count":
            len(default_macro_scenarios()),

        "combination_count": len(matrix),

        "reported_trajectories":
            len(matrix) * simulations,

        "simulations_per_combination": simulations,

        "seed": seed,

        "risk_threshold": risk_threshold,

        "equal_weight_baseline_risk":
            sum(
                row["baseline_risk"]
                for row in results
            ) / len(results),

        "equal_weight_mean_resilience":
            sum(
                row["resilience_score"]
                for row in results
            ) / len(results),

        "customers": results,

        "scenario_summary": scenario_summary,

        "matrix": matrix
    }
