"""BorderWise V11.1 capital allocation and accounting."""

from dataclasses import dataclass
from math import isfinite, fsum

from engine.fx import transfer_cost, validate
from engine.cashflow import project_cashflow


@dataclass(frozen=True)
class CapitalAllocation:
    name: str = "Baseline"
    converted_usd: float = 0.0
    external_usd: float = 0.0
    advance_days: int = 0

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Allocation name is required.")

        validate(self.converted_usd, "Converted USD")
        validate(self.external_usd, "External USD")

        if (
            isinstance(self.advance_days, bool)
            or not isinstance(self.advance_days, int)
            or not 0 <= self.advance_days <= 90
        ):
            raise ValueError("Invalid advance days.")


@dataclass(frozen=True)
class CapitalConstraints:
    minimum_home_reserve: float = 0.0
    maximum_external_usd: float = 0.0
    maximum_converted_usd: float = 10000.0
    maximum_advance_days: int = 14

    def __post_init__(self):
        validate(
            self.minimum_home_reserve,
            "Minimum home reserve"
        )

        validate(
            self.maximum_external_usd,
            "Maximum external USD"
        )

        validate(
            self.maximum_converted_usd,
            "Maximum converted USD"
        )

        if (
            isinstance(self.maximum_advance_days, bool)
            or not isinstance(self.maximum_advance_days, int)
            or not 0 <= self.maximum_advance_days <= 90
        ):
            raise ValueError("Invalid maximum advance days.")


def allocate_capital(
    initial_home,
    initial_usd,
    exchange_rate,
    allocation=None,
    constraints=None,
    markup_pct=0.0,
    fixed_fee=0.0
):
    """Evaluate immediate capital reallocation."""

    allocation = allocation or CapitalAllocation()
    constraints = constraints or CapitalConstraints()

    validate(initial_home, "Initial home capital")
    validate(initial_usd, "Initial USD capital")
    validate(exchange_rate, "Exchange rate", positive=True)
    validate(markup_pct, "Markup")
    validate(fixed_fee, "Fixed fee")

    converted = allocation.converted_usd
    external = allocation.external_usd

    cost = transfer_cost(
        converted,
        exchange_rate,
        markup_pct,
        fixed_fee if converted > 0 else 0.0
    )

    home_after = initial_home - cost.total_cost
    usd_after = initial_usd + converted + external

    violations = []

    if home_after < -1e-8:
        violations.append("Insufficient home capital")

    if home_after < constraints.minimum_home_reserve - 1e-8:
        violations.append("Minimum home reserve violated")

    if converted > constraints.maximum_converted_usd:
        violations.append("Conversion limit exceeded")

    if external > constraints.maximum_external_usd:
        violations.append("External funding limit exceeded")

    if allocation.advance_days > constraints.maximum_advance_days:
        violations.append("Transfer timing limit exceeded")

    wealth_before = initial_home / exchange_rate + initial_usd
    wealth_after = home_after / exchange_rate + usd_after

    fees_usd = cost.total_fees / exchange_rate

    return {
        "allocation": allocation.name,
        "converted_usd": converted,
        "external_usd": external,
        "advance_days": allocation.advance_days,

        "initial_home": initial_home,
        "initial_usd": initial_usd,

        "home_after": home_after,
        "usd_after": usd_after,

        "conversion_principal_home": cost.base_cost,
        "conversion_cost_home": cost.total_cost,
        "conversion_fees_home": cost.total_fees,
        "conversion_fees_usd": fees_usd,

        "wealth_before_usd": wealth_before,
        "wealth_after_usd": wealth_after,
        "wealth_change_usd": external - fees_usd,

        "feasible": not violations,
        "violations": violations
    }


def maximum_affordable_conversion(
    initial_home,
    exchange_rate,
    minimum_home_reserve=0.0,
    markup_pct=0.0,
    fixed_fee=0.0
):
    """Maximum immediate USD conversion within available funds."""

    validate(initial_home, "Initial home capital")
    validate(exchange_rate, "Exchange rate", positive=True)
    validate(minimum_home_reserve, "Minimum home reserve")
    validate(markup_pct, "Markup")
    validate(fixed_fee, "Fixed fee")

    available = initial_home - minimum_home_reserve

    if available <= fixed_fee:
        return 0.0

    return (
        (available - fixed_fee)
        / (exchange_rate * (1 + markup_pct / 100))
    )


def structural_funding_assessment(
    initial_home,
    initial_usd,
    events,
    fx_mean_pct=0.0,
    additional_usd=0.0,
    reference_rate=None
):
    """Optimistic aggregate funding sufficiency assessment.

    Ignores transfer fees and timing constraints.
    Excludes the designated stochastic emergency expense.

    A positive gap establishes a structural deficit under
    the specified neutral FX assumptions. A zero gap does
    not establish that the payment schedule is feasible.
    """

    validate(initial_home, "Initial home capital")
    validate(initial_usd, "Initial USD capital")
    validate(additional_usd, "Additional USD")

    if not isfinite(fx_mean_pct) or fx_mean_pct <= -100:
        raise ValueError("Invalid FX assumption.")

    events = tuple(events)

    if reference_rate is not None:
        validate(reference_rate, "Reference rate", positive=True)

    rates = [
        event.exchange_rate
        for event in events
        if event.kind == "transfer"
    ]

    if reference_rate is not None:
        rates.append(reference_rate)

    home_resources = initial_home + fsum(
        e.amount for e in events
        if e.kind == "home_income"
    )

    usd_resources = initial_usd + additional_usd + fsum(
        e.amount for e in events
        if e.kind == "usd_income"
    )

    obligations = fsum(
        e.amount for e in events
        if e.kind == "expense"
        and e.name.lower() != "emergency expense"
    )

    neutral_events = [
        e for e in events
        if not (
            e.kind == "expense"
            and e.name.lower() == "emergency expense"
        )
    ]

    neutral = project_cashflow(
        initial_home,
        initial_usd + additional_usd,
        neutral_events,
        fx_shock_pct=fx_mean_pct
    )

    if rates:
        optimistic_rate = min(rates) * (
            1 + fx_mean_pct / 100
        )

        upper_bound = (
            usd_resources
            + home_resources / optimistic_rate
        )

    elif home_resources == 0:
        optimistic_rate = None
        upper_bound = usd_resources

    else:
        optimistic_rate = None
        upper_bound = None

    gap = (
        max(0.0, obligations - upper_bound)
        if upper_bound is not None
        else None
    )

    if gap is not None and gap > 1e-8:
        diagnosis = "Structural funding deficit"

    elif neutral["status"] == "FUNDED":
        diagnosis = "Neutral schedule funded"

    elif upper_bound is None:
        diagnosis = "Aggregate funding undetermined"

    else:
        diagnosis = "Residual deterministic risk"

    return {
        "home_resources": home_resources,
        "usd_resources": usd_resources,
        "optimistic_exchange_rate": optimistic_rate,
        "aggregate_usd_upper_bound": upper_bound,
        "base_obligations_usd": obligations,
        "structural_gap_lower_bound": gap,
        "structural_deficit": (
            gap is not None and gap > 1e-8
        ),
        "neutral_schedule_gap": neutral["maximum_shortfall"],
        "neutral_failed_transfers": neutral["failed_transfers"],
        "diagnosis": diagnosis
    }
