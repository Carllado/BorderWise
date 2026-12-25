"""BorderWise V12.2 education financing affordability."""

from dataclasses import dataclass, replace
from math import fsum

from engine.loan_math import (
    LoanTerms,
    analyze_loan,
    principal_for_net_funding,
    validate_amount
)


def validate_fraction(value, name):
    value = validate_amount(value, name)

    if value > 1:
        raise ValueError(f"{name} must be between 0 and 1.")

    return value


@dataclass(frozen=True)
class RepaymentProfile:

    annual_gross_income: float = 60000.0
    effective_tax_rate: float = 0.20
    monthly_living_expenses: float = 2500.0
    existing_monthly_debt: float = 200.0
    monthly_savings_target: float = 500.0
    maximum_debt_to_income: float = 0.15

    def __post_init__(self):

        for name in [
            "annual_gross_income",
            "monthly_living_expenses",
            "existing_monthly_debt",
            "monthly_savings_target"
        ]:
            validate_amount(getattr(self, name), name)

        validate_fraction(
            self.effective_tax_rate,
            "Effective tax rate"
        )

        validate_fraction(
            self.maximum_debt_to_income,
            "Maximum debt-to-income ratio"
        )


def repayment_capacity(profile):

    gross = profile.annual_gross_income / 12

    net = gross * (1 - profile.effective_tax_rate)

    cashflow_capacity = (
        net
        - profile.monthly_living_expenses
        - profile.existing_monthly_debt
        - profile.monthly_savings_target
    )

    debt_capacity = (
        gross * profile.maximum_debt_to_income
        - profile.existing_monthly_debt
    )

    capacity = max(
        0.0,
        min(cashflow_capacity, debt_capacity)
    )

    return {
        "monthly_gross_income": gross,
        "monthly_net_income": net,
        "cashflow_capacity": cashflow_capacity,
        "debt_ratio_capacity": debt_capacity,
        "maximum_monthly_loan_payment": capacity,
        "baseline_budget_feasible":
            cashflow_capacity >= -1e-8
            and debt_capacity >= -1e-8,
        "binding_constraint": (
            "Cash flow"
            if cashflow_capacity <= debt_capacity
            else "Debt-to-income threshold"
        )
    }


def maximum_affordable_principal(terms, profile):
    """Maximum principal under modeled payment limits."""

    capacity = repayment_capacity(profile)

    if not capacity["baseline_budget_feasible"]:
        return 0.0

    unit = analyze_loan(
        replace(
            terms,
            principal=1.0,
            extra_monthly_payment=0.0
        )
    )

    grace_payment = max(
        (
            row["payment"]
            for row in unit["schedule"]
            if row["phase"] == "grace"
        ),
        default=0.0
    )

    repayment_factor = unit["required_monthly_payment"]

    available = capacity["maximum_monthly_loan_payment"]

    repayment_limit = max(
        0.0,
        available - terms.extra_monthly_payment
    ) / repayment_factor

    if grace_payment > 0:
        return min(
            repayment_limit,
            available / grace_payment
        )

    return repayment_limit


def assess_financing(
    required_funding,
    terms,
    profile
):

    required_funding = validate_amount(
        required_funding,
        "Required funding"
    )

    loan = analyze_loan(terms)

    capacity = repayment_capacity(profile)

    gross = capacity["monthly_gross_income"]
    net = capacity["monthly_net_income"]

    peak_payment = max(
        (row["payment"] for row in loan["schedule"]),
        default=0.0
    )

    total_debt = (
        profile.existing_monthly_debt
        + peak_payment
    )

    debt_ratio = (
        total_debt / gross
        if gross > 0
        else (0.0 if total_debt == 0 else None)
    )

    surplus = (
        net
        - profile.monthly_living_expenses
        - profile.existing_monthly_debt
        - profile.monthly_savings_target
        - peak_payment
    )

    remaining_gap = max(
        0.0,
        required_funding - loan["net_proceeds"]
    )

    affordable = (
        capacity["baseline_budget_feasible"]
        and peak_payment <= (
            capacity["maximum_monthly_loan_payment"] + 1e-8
        )
    )

    funding_sufficient = remaining_gap <= 1e-8

    max_principal = maximum_affordable_principal(
        terms,
        profile
    )

    max_net = max_principal * (
        1 - terms.origination_fee_pct / 100
    )

    if affordable and funding_sufficient:
        status = "MODELED TARGETS MET"

    elif not affordable and not funding_sufficient:
        status = "FUNDING AND AFFORDABILITY GAP"

    elif not affordable:
        status = "REPAYMENT CAPACITY EXCEEDED"

    else:
        status = "INSUFFICIENT NET FUNDING"

    return {
        "required_funding": required_funding,
        "gross_principal": loan["principal"],
        "net_proceeds": loan["net_proceeds"],
        "remaining_funding_gap": remaining_gap,
        "funding_sufficient": funding_sufficient,
        "required_monthly_payment":
            loan["required_monthly_payment"],
        "peak_monthly_payment": peak_payment,
        "monthly_gross_income": gross,
        "monthly_net_income": net,
        "monthly_surplus": surplus,
        "debt_to_income": debt_ratio,
        "maximum_monthly_payment":
            capacity["maximum_monthly_loan_payment"],
        "maximum_affordable_principal": max_principal,
        "maximum_affordable_net_funding": max_net,
        "unfunded_after_affordable_borrowing": max(
            0.0,
            required_funding - max_net
        ),
        "total_financing_cost":
            loan["total_financing_cost"],
        "total_repayment": loan["total_repayment"],
        "affordable": affordable,
        "status": status,
        "capacity": capacity,
        "loan": loan
    }


def size_loan_for_funding(
    required_funding,
    terms
):

    principal = principal_for_net_funding(
        required_funding,
        terms.origination_fee_pct
    )

    return replace(
        terms,
        principal=principal
    )


def stress_repayment(
    required_funding,
    terms,
    profile,
    income_shock_pct=0.0,
    expense_shock_pct=0.0
):

    income_shock_pct = float(income_shock_pct)
    expense_shock_pct = float(expense_shock_pct)

    if not -100 <= income_shock_pct <= 100:
        raise ValueError("Invalid income shock.")

    if not -100 <= expense_shock_pct <= 200:
        raise ValueError("Invalid expense shock.")

    stressed = replace(
        profile,
        annual_gross_income=(
            profile.annual_gross_income
            * (1 + income_shock_pct / 100)
        ),
        monthly_living_expenses=(
            profile.monthly_living_expenses
            * (1 + expense_shock_pct / 100)
        )
    )

    result = assess_financing(
        required_funding,
        terms,
        stressed
    )

    result["income_shock_pct"] = income_shock_pct
    result["expense_shock_pct"] = expense_shock_pct

    return result


def financing_stress_test(
    required_funding,
    terms,
    profile
):

    scenarios = [
        ("Baseline", 0, 0),
        ("Income reduction 10%", -10, 0),
        ("Income reduction 20%", -20, 0),
        ("Income reduction 30%", -30, 0),
        ("Living expenses +10%", 0, 10),
        ("Living expenses +20%", 0, 20),
        ("Combined stress", -20, 20),
        ("Severe combined stress", -30, 30)
    ]

    rows = []

    for name, income, expenses in scenarios:

        result = stress_repayment(
            required_funding,
            terms,
            profile,
            income_shock_pct=income,
            expense_shock_pct=expenses
        )

        rows.append({
            "scenario": name,
            "income_shock_pct": income,
            "expense_shock_pct": expenses,
            "monthly_net_income":
                result["monthly_net_income"],
            "monthly_surplus":
                result["monthly_surplus"],
            "debt_to_income":
                result["debt_to_income"],
            "maximum_affordable_principal":
                result["maximum_affordable_principal"],
            "affordable": result["affordable"],
            "funding_sufficient":
                result["funding_sufficient"],
            "status": result["status"]
        })

    return rows


def financing_adjusted_npv(
    unlevered_npv,
    terms,
    annual_discount_rate=0.05,
    disbursement_month=0
):
    """Add financing cash flows to an unlevered NPV."""

    from math import isfinite
    from engine.loan_math import validate_months

    unlevered_npv = float(unlevered_npv)
    annual_discount_rate = float(annual_discount_rate)

    if not isfinite(unlevered_npv):
        raise ValueError("NPV must be finite.")

    if (
        not isfinite(annual_discount_rate)
        or not -1 < annual_discount_rate <= 1
    ):
        raise ValueError("Invalid annual discount rate.")

    disbursement_month = validate_months(
        disbursement_month,
        "Disbursement month"
    )

    loan = analyze_loan(terms)

    pv_proceeds = (
        loan["net_proceeds"]
        / (1 + annual_discount_rate)
        ** (disbursement_month / 12)
    )

    pv_repayments = fsum(
        row["payment"]
        / (1 + annual_discount_rate)
        ** (
            (disbursement_month + row["month"]) / 12
        )
        for row in loan["schedule"]
    )

    financing_npv = pv_proceeds - pv_repayments

    return {
        "unlevered_npv": unlevered_npv,
        "present_value_loan_proceeds": pv_proceeds,
        "present_value_repayments": pv_repayments,
        "financing_npv": financing_npv,
        "financing_adjusted_npv":
            unlevered_npv + financing_npv
    }
