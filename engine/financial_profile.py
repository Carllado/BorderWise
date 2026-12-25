"""BorderWise V13.1 unified customer financial profile."""

from dataclasses import dataclass, field, replace
from datetime import date
from math import fsum

from engine.fx import validate
from engine.cashflow import CashEvent, project_cashflow
from engine.monte_carlo import SimulationConfig
from engine.capital_allocation import structural_funding_assessment


SUPPORTED_CURRENCIES = ("TWD", "JPY", "INR", "KRW", "USD")


@dataclass(frozen=True)
class CustomerProfile:

    name: str = "My education plan"
    institution: str = ""
    pathway: str = "Undergraduate"

    currency: str = "TWD"
    exchange_rate: float = 32.0

    initial_home: float = 1200000.0
    initial_usd: float = 5000.0

    markup_pct: float = 0.5
    fixed_fee: float = 500.0

    start_date: str = "2027-01-01"
    end_date: str = "2027-03-31"

    minimum_home_reserve: float = 100000.0
    maximum_external_usd: float = 0.0

    events: tuple = ()

    risk_config: SimulationConfig = field(
        default_factory=SimulationConfig
    )

    def __post_init__(self):

        if not self.name.strip():
            raise ValueError("Profile name is required.")

        if self.currency not in SUPPORTED_CURRENCIES:
            raise ValueError("Unsupported currency.")

        validate(
            self.exchange_rate,
            "Exchange rate",
            positive=True
        )

        if self.currency == "USD" and self.exchange_rate != 1:
            raise ValueError("USD reference rate must equal 1.")

        for value, label in [
            (self.initial_home, "Home savings"),
            (self.initial_usd, "Accessible USD"),
            (self.markup_pct, "Transfer markup"),
            (self.fixed_fee, "Transfer fee"),
            (self.minimum_home_reserve, "Home reserve"),
            (self.maximum_external_usd, "External funding limit")
        ]:
            validate(value, label)

        start = date.fromisoformat(self.start_date)
        end = date.fromisoformat(self.end_date)

        if end < start:
            raise ValueError("Invalid financial planning period.")

        if not isinstance(self.risk_config, SimulationConfig):
            raise ValueError("Invalid risk configuration.")

        if self.risk_config.additional_usd != 0:
            raise ValueError(
                "Additional USD must not be embedded "
                "in the baseline risk configuration."
            )

        events = tuple(self.events)

        for event in events:

            if not isinstance(event, CashEvent):
                raise ValueError("Invalid financial event.")

            event_date = date.fromisoformat(event.date)

            if not start <= event_date <= end:
                raise ValueError(
                    f"Event outside planning period: {event.name}"
                )

        emergency_count = sum(
            event.kind == "expense"
            and event.name.lower() == "emergency expense"
            for event in events
        )

        if emergency_count > 1:
            raise ValueError("Only one emergency event is supported.")

        if (
            self.risk_config.emergency_probability > 0
            and emergency_count != 1
        ):
            raise ValueError(
                "Emergency risk requires one Emergency expense event."
            )

        if self.currency == "USD" and (
            self.risk_config.fx_mean_pct != 0
            or self.risk_config.fx_std_pct != 0
        ):
            raise ValueError(
                "USD-to-USD profiles cannot have currency shocks."
            )

        object.__setattr__(self, "events", events)

    def normalized_events(self):

        """Apply shared transfer assumptions to every transfer."""

        return tuple(
            replace(
                event,
                exchange_rate=self.exchange_rate,
                markup_pct=self.markup_pct,
                fixed_fee=self.fixed_fee
            )
            if event.kind == "transfer"
            else event
            for event in self.events
        )

    def engine_inputs(self):

        return {
            "initial_home": self.initial_home,
            "initial_usd": self.initial_usd,
            "events": self.normalized_events()
        }


def profile_overview(profile):

    events = profile.normalized_events()

    structural = structural_funding_assessment(
        profile.initial_home,
        profile.initial_usd,
        events,
        reference_rate=profile.exchange_rate
    )

    deterministic = project_cashflow(
        **profile.engine_inputs()
    )

    base_expenses = structural["base_obligations_usd"]

    emergency_expenses = fsum(
        event.amount
        for event in events
        if event.kind == "expense"
        and event.name.lower() == "emergency expense"
    )

    resources = structural["aggregate_usd_upper_bound"]

    return {
        "name": profile.name,
        "currency": profile.currency,
        "event_count": len(events),

        "initial_resources_usd": (
            profile.initial_home / profile.exchange_rate
            + profile.initial_usd
        ),

        "aggregate_resources_usd": resources,
        "base_expenses_usd": base_expenses,
        "emergency_expenses_usd": emergency_expenses,

        "aggregate_buffer_usd": resources - base_expenses,

        "coverage_pct": (
            resources / base_expenses * 100
            if base_expenses > 0
            else None
        ),

        "structural_gap_usd": (
            structural["structural_gap_lower_bound"]
        ),

        "planned_transfer_usd": fsum(
            event.amount
            for event in events
            if event.kind == "transfer"
        ),

        "maximum_shortfall_usd": (
            deterministic["maximum_shortfall"]
        ),

        "first_shortfall_date": (
            deterministic["first_shortfall_date"]
        ),

        "ending_home": deterministic["ending_home"],
        "ending_usd": deterministic["ending_usd"],

        "transfer_fees_home": (
            deterministic["total_transfer_fees"]
        ),

        "failed_transfers": (
            deterministic["failed_transfers"]
        ),

        "status": deterministic["status"],

        "structural_assessment": structural,
        "cashflow": deterministic
    }
