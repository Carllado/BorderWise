"""BorderWise V12.1 fixed-rate education loan mathematics."""

from dataclasses import dataclass
from math import isfinite, log1p, expm1, fsum
from numbers import Integral


def validate_amount(value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be numeric.")

    value = float(value)

    if not isfinite(value) or value < 0:
        raise ValueError(
            f"{name} must be finite and nonnegative."
        )

    return value


def validate_months(value, name, minimum=0, maximum=600):
    if (
        isinstance(value, bool)
        or not isinstance(value, Integral)
        or not minimum <= value <= maximum
    ):
        raise ValueError(
            f"{name} must be an integer between "
            f"{minimum} and {maximum}."
        )

    return int(value)


def validate_rate(rate):
    rate = validate_amount(rate, "Annual interest rate")

    if rate > 1:
        raise ValueError(
            "Annual interest rate must be a decimal "
            "between 0 and 1."
        )

    return rate


@dataclass(frozen=True)
class LoanTerms:

    principal: float
    annual_rate: float
    repayment_months: int

    grace_months: int = 0
    grace_mode: str = "capitalized"
    origination_fee_pct: float = 0.0
    extra_monthly_payment: float = 0.0

    def __post_init__(self):

        validate_amount(self.principal, "Principal")
        validate_rate(self.annual_rate)

        validate_months(
            self.repayment_months,
            "Repayment months",
            minimum=1
        )

        validate_months(
            self.grace_months,
            "Grace months",
            maximum=120
        )

        validate_amount(
            self.extra_monthly_payment,
            "Additional monthly payment"
        )

        fee = validate_amount(
            self.origination_fee_pct,
            "Origination fee percentage"
        )

        if fee >= 100:
            raise ValueError(
                "Origination fee must be below 100%."
            )

        if self.grace_mode not in {
            "capitalized",
            "interest_only",
            "interest_free"
        }:
            raise ValueError("Invalid grace period mode.")


def monthly_payment(
    principal,
    annual_rate,
    repayment_months
):
    """Required fixed monthly payment."""

    principal = validate_amount(principal, "Principal")
    annual_rate = validate_rate(annual_rate)

    months = validate_months(
        repayment_months,
        "Repayment months",
        minimum=1
    )

    if principal == 0:
        return 0.0

    rate = annual_rate / 12

    if rate == 0:
        return principal / months

    denominator = -expm1(
        -months * log1p(rate)
    )

    return principal * rate / denominator


def amortization_schedule(terms):
    """Generate grace-period and repayment cash flows."""

    if not isinstance(terms, LoanTerms):
        raise TypeError("Expected LoanTerms.")

    principal = float(terms.principal)
    balance = principal
    rate = terms.annual_rate / 12

    rows = []

    if principal == 0:
        return rows

    for month in range(1, terms.grace_months + 1):

        opening = balance

        interest = (
            0.0
            if terms.grace_mode == "interest_free"
            else opening * rate
        )

        payment = (
            interest
            if terms.grace_mode == "interest_only"
            else 0.0
        )

        capitalized = (
            interest
            if terms.grace_mode == "capitalized"
            else 0.0
        )

        balance = opening + capitalized

        rows.append({
            "month": month,
            "phase": "grace",
            "opening_balance": opening,
            "interest_accrued": interest,
            "interest_paid": payment,
            "capitalized_interest": capitalized,
            "principal_paid": 0.0,
            "payment": payment,
            "closing_balance": balance
        })

    required = monthly_payment(
        balance,
        terms.annual_rate,
        terms.repayment_months
    )

    target = required + terms.extra_monthly_payment

    for period in range(1, terms.repayment_months + 1):

        opening = balance
        interest = opening * rate

        if period == terms.repayment_months:
            payment = opening + interest
        else:
            payment = min(
                target,
                opening + interest
            )

        principal_paid = payment - interest

        balance = max(
            0.0,
            opening - principal_paid
        )

        rows.append({
            "month": terms.grace_months + period,
            "phase": "repayment",
            "opening_balance": opening,
            "interest_accrued": interest,
            "interest_paid": interest,
            "capitalized_interest": 0.0,
            "principal_paid": principal_paid,
            "payment": payment,
            "closing_balance": balance
        })

        if balance <= 1e-10:
            break

    return rows


def analyze_loan(terms):
    """Summarize financing cost and debt accounting."""

    rows = amortization_schedule(terms)

    principal = float(terms.principal)

    fee = (
        principal
        * terms.origination_fee_pct
        / 100
    )

    net_proceeds = principal - fee

    grace_rows = [
        row for row in rows
        if row["phase"] == "grace"
    ]

    repayment_rows = [
        row for row in rows
        if row["phase"] == "repayment"
    ]

    capitalized = fsum(
        row["capitalized_interest"]
        for row in rows
    )

    total_interest = fsum(
        row["interest_accrued"]
        for row in rows
    )

    total_payment = fsum(
        row["payment"]
        for row in rows
    )

    total_principal_paid = fsum(
        row["principal_paid"]
        for row in rows
    )

    total_interest_paid = fsum(
        row["interest_paid"]
        for row in rows
    )

    repayment_principal = principal + capitalized

    required = monthly_payment(
        repayment_principal,
        terms.annual_rate,
        terms.repayment_months
    )

    ending_balance = (
        rows[-1]["closing_balance"]
        if rows else 0.0
    )

    return {
        "principal": principal,
        "annual_rate": terms.annual_rate,
        "origination_fee": fee,
        "net_proceeds": net_proceeds,

        "grace_months": terms.grace_months,
        "grace_mode": terms.grace_mode,

        "grace_interest": fsum(
            row["interest_accrued"]
            for row in grace_rows
        ),

        "grace_payments": fsum(
            row["payment"]
            for row in grace_rows
        ),

        "capitalized_interest": capitalized,
        "repayment_principal": repayment_principal,

        "required_monthly_payment": required,

        "target_monthly_payment": (
            required + terms.extra_monthly_payment
            if principal > 0 else 0.0
        ),

        "contractual_repayment_months":
            terms.repayment_months,

        "actual_repayment_months":
            len(repayment_rows),

        "months_saved": (
            terms.repayment_months
            - len(repayment_rows)
            if principal > 0 else 0
        ),

        "total_duration_months": len(rows),

        "total_interest": total_interest,
        "total_interest_paid": total_interest_paid,
        "total_principal_paid": total_principal_paid,
        "total_repayment": total_payment,

        "total_financing_cost": (
            total_interest + fee
        ),

        "ending_balance": ending_balance,

        "principal_accounting_error": (
            repayment_principal
            - total_principal_paid
            - ending_balance
        ),

        "payment_accounting_error": (
            total_payment
            - total_principal_paid
            - total_interest_paid
        ),

        "financing_accounting_error": (
            total_payment
            - net_proceeds
            - total_interest
            - fee
            + ending_balance
        ),

        "schedule": rows
    }


def principal_for_net_funding(
    required_funding,
    origination_fee_pct=0.0
):
    """Gross principal needed after deducted fees."""

    funding = validate_amount(
        required_funding,
        "Required funding"
    )

    fee = validate_amount(
        origination_fee_pct,
        "Origination fee percentage"
    )

    if fee >= 100:
        raise ValueError("Origination fee must be below 100%.")

    return funding / (1 - fee / 100)
