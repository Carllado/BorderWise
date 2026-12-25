"""BorderWise V8.3 customer-level financial intelligence."""

from dataclasses import replace

from data.customer_profiles import customer_portfolio

from engine.risk_attribution import analyze_risk_factors
from engine.decision import compare_strategies
from engine.capital_allocation import structural_funding_assessment


def classify_risk(probability):
    if not 0 <= probability <= 1:
        raise ValueError("Invalid risk probability.")

    if probability < 0.05:
        return "LOW"

    if probability < 0.20:
        return "MODERATE"

    if probability < 0.50:
        return "HIGH"

    return "CRITICAL"


def diagnose_customer(customer, simulations=None, seed=None):

    config = customer["config"]

    if simulations is not None:
        config = replace(
            config,
            simulations=simulations
        )

    if seed is not None:
        config = replace(config, seed=seed)

    args = (
        customer["initial_home"],
        customer["initial_usd"],
        customer["events"],
        config
    )

    attribution = analyze_risk_factors(*args)
    strategies = compare_strategies(*args)

    baseline = attribution["baseline"]

    residual = attribution[
        "residual_risk_probability"
    ]

    structural = structural_funding_assessment(
        customer["initial_home"],
        customer["initial_usd"],
        customer["events"],
        fx_mean_pct=config.fx_mean_pct,
        additional_usd=config.additional_usd
    )

    if structural["structural_deficit"]:
        diagnosis = "Structural funding deficit"
    elif attribution["dominant_factor"]:
        diagnosis = attribution["dominant_factor"]
    elif residual > 0:
        diagnosis = "Residual deterministic risk"
    else:
        diagnosis = "No dominant modeled risk factor"

    best = min(
        strategies,
        key=lambda row: (
            row["financial_risk_probability"],
            row["additional_usd"],
            row["advance_days"]
        )
    )

    probability = baseline[
        "financial_risk_probability"
    ]

    return {
        "customer_id": customer["customer_id"],
        "name": customer["name"],
        "currency": customer["currency"],
        "simulations": config.simulations,
        "seed": config.seed,
        "risk_probability": probability,
        "risk_class": classify_risk(probability),
        "expected_funding_gap":
            baseline["expected_funding_gap"],
        "var95": baseline["var95"],
        "cvar95": baseline["cvar95"],
        "diagnosis": diagnosis,
        "structural_assessment": structural,
        "expected_driver": customer["expected_driver"],
        "residual_risk_probability": residual,
        "lowest_risk_strategy": best["strategy"],
        "strategy_risk_probability":
            best["financial_risk_probability"],
        "strategy_risk_reduction_pp":
            best["risk_reduction_pp"],
        "strategy_additional_usd":
            best["additional_usd"],
        "strategy_advance_days":
            best["advance_days"],
        "attribution": attribution,
        "strategies": strategies
    }


def evaluate_portfolio(
    customers=None,
    simulations=10000,
    seed=42
):
    if customers is None:
        customers = customer_portfolio()

    customers = tuple(customers)

    if not customers:
        raise ValueError("Customer portfolio is empty.")

    ids = [c["customer_id"] for c in customers]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate customer IDs.")

    rows = [
        diagnose_customer(
            customer,
            simulations,
            seed
        )
        for customer in customers
    ]

    counts = {
        level: sum(
            row["risk_class"] == level
            for row in rows
        )
        for level in (
            "LOW", "MODERATE", "HIGH", "CRITICAL"
        )
    }

    return {
        "customer_count": len(rows),
        "simulations_per_customer": simulations,
        "seed": seed,
        "risk_class_counts": counts,
        "equal_weight_mean_risk": (
            sum(row["risk_probability"] for row in rows)
            / len(rows)
        ),
        "equal_weight_strategy_risk": (
            sum(
                row["strategy_risk_probability"]
                for row in rows
            ) / len(rows)
        ),
        "customers": rows
    }
