"""BorderWise V10.1 investment mathematics."""

from math import isfinite, fsum
from numbers import Integral


def validate_number(value, name):

    value = float(value)

    if not isfinite(value):
        raise ValueError(f"{name} must be finite")

    return value


def validate_rate(rate):

    rate = validate_number(rate, "Rate")

    if rate <= -1:
        raise ValueError("Rate must exceed -100%")

    return rate


def validate_periods(periods):

    if (
        isinstance(periods, bool)
        or not isinstance(periods, Integral)
        or periods < 0
    ):
        raise ValueError(
            "Periods must be a nonnegative integer"
        )

    return int(periods)


def validate_cashflows(cashflows):

    values = tuple(
        validate_number(value, "Cash flow")
        for value in cashflows
    )

    if not values:
        raise ValueError(
            "At least one cash flow is required"
        )

    return values


def present_value(amount, rate, periods):

    amount = validate_number(amount, "Amount")
    rate = validate_rate(rate)
    periods = validate_periods(periods)

    return amount / (1 + rate) ** periods


def future_value(amount, rate, periods):

    amount = validate_number(amount, "Amount")
    rate = validate_rate(rate)
    periods = validate_periods(periods)

    return amount * (1 + rate) ** periods


def discounted_cashflows(cashflows, rate):

    values = validate_cashflows(cashflows)
    rate = validate_rate(rate)

    return [
        present_value(value, rate, period)
        for period, value in enumerate(values)
    ]


def net_present_value(cashflows, rate):

    return fsum(
        discounted_cashflows(cashflows, rate)
    )


def sign_changes(cashflows):

    values = validate_cashflows(cashflows)

    signs = [
        1 if value > 0 else -1
        for value in values
        if value != 0
    ]

    return sum(
        first != second
        for first, second in zip(signs, signs[1:])
    )


def internal_rate_of_return(cashflows):

    values = validate_cashflows(cashflows)

    nonzero = [
        value for value in values
        if value != 0
    ]

    if (
        not nonzero
        or nonzero[0] >= 0
        or nonzero[-1] <= 0
        or sign_changes(values) != 1
    ):
        return None

    # Solve in discount-factor space.
    # x = 1 / (1 + IRR)
    # NPV = sum(CF[t] * x**t)

    scale = max(abs(value) for value in values)

    coefficients = [
        value / scale for value in values
    ]

    # Remove leading zero cash flows.
    while coefficients[0] == 0:
        coefficients.pop(0)

    def polynomial(x):

        result = 0.0

        for value in reversed(coefficients):
            result = result * x + value

        return result

    lower = 0.0
    upper = 1.0

    while polynomial(upper) < 0:

        upper *= 2

        if upper > 1e12:
            return None

    for _ in range(200):

        midpoint = (lower + upper) / 2
        value = polynomial(midpoint)

        if value == 0:
            lower = upper = midpoint
            break

        if value > 0:
            upper = midpoint
        else:
            lower = midpoint

        if upper - lower <= 1e-14 * upper:
            break

    root = (lower + upper) / 2

    if root <= 0:
        return None

    return 1 / root - 1


def return_on_investment(cashflows):

    values = validate_cashflows(cashflows)

    costs = -fsum(
        value for value in values
        if value < 0
    )

    if costs == 0:
        return None

    return fsum(values) / costs


def profitability_index(cashflows, rate):

    discounted = discounted_cashflows(
        cashflows, rate
    )

    costs = -fsum(
        value for value in discounted
        if value < 0
    )

    benefits = fsum(
        value for value in discounted
        if value > 0
    )

    if costs == 0:
        return None

    return benefits / costs


def payback_period(cashflows, rate=None):

    values = validate_cashflows(cashflows)

    if rate is not None:
        values = discounted_cashflows(values, rate)

    nonzero = [
        value for value in values
        if value != 0
    ]

    if (
        not nonzero
        or nonzero[0] >= 0
        or sign_changes(values) != 1
    ):
        return None

    balance = 0.0
    tolerance = max(
        1e-12,
        1e-12 * fsum(abs(v) for v in values)
    )

    for period, value in enumerate(values):

        previous = balance
        balance += value

        if (
            period > 0
            and previous < 0
            and balance >= -tolerance
            and value > 0
        ):

            return (
                period - 1
                + min(1.0, -previous / value)
            )

    return None


def break_even_annual_benefit(
    costs,
    rate,
    first_benefit_year,
    benefit_years
):

    values = validate_cashflows(costs)
    rate = validate_rate(rate)

    first = validate_periods(
        first_benefit_year
    )

    years = validate_periods(benefit_years)

    if years == 0:
        raise ValueError(
            "At least one benefit year is required"
        )

    if any(value > 0 for value in values):
        raise ValueError(
            "Cost cash flows must be nonpositive"
        )

    pv_cost = -net_present_value(values, rate)

    annuity_factor = fsum(
        present_value(1, rate, period)
        for period in range(first, first + years)
    )

    return pv_cost / annuity_factor


def analyze_investment(cashflows, rate):

    values = validate_cashflows(cashflows)
    rate = validate_rate(rate)

    discounted = discounted_cashflows(
        values, rate
    )

    cumulative = []
    cumulative_discounted = []

    nominal_balance = 0.0
    discounted_balance = 0.0

    for nominal, adjusted in zip(
        values, discounted
    ):

        nominal_balance += nominal
        discounted_balance += adjusted

        cumulative.append(nominal_balance)
        cumulative_discounted.append(
            discounted_balance
        )

    return {

        "discount_rate": rate,

        "nominal_cost":
            -fsum(v for v in values if v < 0),

        "nominal_benefit":
            fsum(v for v in values if v > 0),

        "present_value_cost":
            -fsum(v for v in discounted if v < 0),

        "present_value_benefit":
            fsum(v for v in discounted if v > 0),

        "npv":
            net_present_value(values, rate),

        "irr":
            internal_rate_of_return(values),

        "roi":
            return_on_investment(values),

        "profitability_index":
            profitability_index(values, rate),

        "payback_period":
            payback_period(values),

        "discounted_payback_period":
            payback_period(values, rate),

        "sign_changes":
            sign_changes(values),

        "cashflows": list(values),

        "discounted_cashflows": discounted,

        "cumulative_cashflows": cumulative,

        "cumulative_discounted_cashflows":
            cumulative_discounted
    }
