"""BorderWise V9.1 macroeconomic scenario engine."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from math import isfinite

from engine.cashflow import project_cashflow


@dataclass(frozen=True)
class MacroScenario:

    scenario_id: str
    name: str

    fx_shock_pct: float = 0.0
    expense_shock_pct: float = 0.0
    funding_shock_pct: float = 0.0
    transfer_delay_days: int = 0

    def __post_init__(self):

        if not self.scenario_id.strip():
            raise ValueError("Scenario ID is required")

        if not self.name.strip():
            raise ValueError("Scenario name is required")

        for value in (
            self.fx_shock_pct,
            self.expense_shock_pct,
            self.funding_shock_pct
        ):

            if not isfinite(value) or value <= -100:
                raise ValueError(
                    "Percentage shocks must be finite "
                    "and greater than -100"
                )

        if (
            not isinstance(self.transfer_delay_days, int)
            or isinstance(self.transfer_delay_days, bool)
            or not 0 <= self.transfer_delay_days <= 90
        ):
            raise ValueError(
                "Transfer delay must be an integer "
                "between 0 and 90 days"
            )


def default_macro_scenarios():

    return [

        MacroScenario(
            "MAC-000", "Baseline"
        ),

        MacroScenario(
            "MAC-001",
            "Moderate depreciation",
            fx_shock_pct=5
        ),

        MacroScenario(
            "MAC-002",
            "Severe depreciation",
            fx_shock_pct=20
        ),

        MacroScenario(
            "MAC-003",
            "Inflation shock",
            expense_shock_pct=10
        ),

        MacroScenario(
            "MAC-004",
            "Banking disruption",
            transfer_delay_days=14
        ),

        MacroScenario(
            "MAC-005",
            "Family income shock",
            funding_shock_pct=-30
        ),

        MacroScenario(
            "MAC-006",
            "Combined stress",
            fx_shock_pct=10,
            expense_shock_pct=5,
            funding_shock_pct=-20,
            transfer_delay_days=7
        ),

        MacroScenario(
            "MAC-007",
            "Severe combined crisis",
            fx_shock_pct=20,
            expense_shock_pct=15,
            funding_shock_pct=-40,
            transfer_delay_days=21
        ),

        MacroScenario(
            "MAC-008",
            "Favorable currency movement",
            fx_shock_pct=-10
        )
    ]


def apply_macro_scenario(
    events,
    scenario,
    funding_event_names=()
):

    """
    Apply deterministic economic shocks.

    Existing savings are preserved.
    Only explicitly designated future income is stressed.
    Emergency expenses are excluded from expense inflation.
    Banking disruption delays the first scheduled transfer.
    FX shocks are applied separately by the cash flow engine.
    """

    ordered = sorted(
        events,
        key=lambda event: date.fromisoformat(event.date)
    )

    funding_names = {
        name.strip().casefold()
        for name in funding_event_names
    }

    expense_multiplier = (
        1 + scenario.expense_shock_pct / 100
    )

    funding_multiplier = (
        1 + scenario.funding_shock_pct / 100
    )

    transformed = []

    transfer_delayed = False
    affected_funding_events = 0
    affected_expense_events = 0

    for event in ordered:

        updated = event

        if (
            event.kind == "expense"
            and event.name.strip().casefold()
            != "emergency expense"
        ):

            updated = replace(
                updated,
                amount=event.amount * expense_multiplier
            )

            if scenario.expense_shock_pct != 0:
                affected_expense_events += 1

        if (
            event.kind in ("home_income", "usd_income")
            and event.name.strip().casefold()
            in funding_names
        ):

            updated = replace(
                updated,
                amount=event.amount * funding_multiplier
            )

            if scenario.funding_shock_pct != 0:
                affected_funding_events += 1

        if (
            event.kind == "transfer"
            and not transfer_delayed
            and scenario.transfer_delay_days > 0
        ):

            delayed_date = (
                date.fromisoformat(event.date)
                + timedelta(
                    days=scenario.transfer_delay_days
                )
            )

            updated = replace(
                updated,
                date=delayed_date.isoformat()
            )

            transfer_delayed = True

        transformed.append(updated)

    return {
        "events": tuple(transformed),
        "affected_funding_events":
            affected_funding_events,
        "affected_expense_events":
            affected_expense_events,
        "transfer_delayed": transfer_delayed
    }


def evaluate_macro_scenario(
    initial_home,
    initial_usd,
    events,
    scenario,
    funding_event_names=()
):

    transformed = apply_macro_scenario(
        events,
        scenario,
        funding_event_names
    )

    result = project_cashflow(
        initial_home,
        initial_usd,
        transformed["events"],
        fx_shock_pct=scenario.fx_shock_pct
    )

    return {

        "scenario_id": scenario.scenario_id,
        "scenario": scenario.name,

        "fx_shock_pct": scenario.fx_shock_pct,
        "expense_shock_pct":
            scenario.expense_shock_pct,
        "funding_shock_pct":
            scenario.funding_shock_pct,
        "transfer_delay_days":
            scenario.transfer_delay_days,

        "ending_home": result["ending_home"],
        "ending_usd": result["ending_usd"],
        "maximum_shortfall":
            result["maximum_shortfall"],
        "first_shortfall_date":
            result["first_shortfall_date"],
        "failed_transfers":
            result["failed_transfers"],
        "total_expenses":
            result["total_expenses"],
        "total_transfer_fees":
            result["total_transfer_fees"],
        "status": result["status"],

        "affected_funding_events":
            transformed["affected_funding_events"],

        "affected_expense_events":
            transformed["affected_expense_events"],

        "transfer_delayed":
            transformed["transfer_delayed"],

        "funding_shock_applied": (
            scenario.funding_shock_pct != 0
            and transformed[
                "affected_funding_events"
            ] > 0
        ),

        "timeline": result["timeline"]
    }


def compare_macro_scenarios(
    initial_home,
    initial_usd,
    events,
    scenarios=None,
    funding_event_names=()
):

    events = tuple(events)
    funding_event_names = tuple(funding_event_names)

    if scenarios is None:
        scenarios = default_macro_scenarios()

    scenarios = tuple(scenarios)

    if not scenarios:
        raise ValueError(
            "At least one scenario is required"
        )

    ids = [
        scenario.scenario_id
        for scenario in scenarios
    ]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scenario IDs")

    baseline = evaluate_macro_scenario(
        initial_home,
        initial_usd,
        events,
        MacroScenario("BASELINE", "Baseline"),
        funding_event_names
    )

    rows = []

    for scenario in scenarios:

        row = evaluate_macro_scenario(
            initial_home,
            initial_usd,
            events,
            scenario,
            funding_event_names
        )

        row["additional_shortfall"] = (
            row["maximum_shortfall"]
            - baseline["maximum_shortfall"]
        )

        row["additional_expenses"] = (
            row["total_expenses"]
            - baseline["total_expenses"]
        )

        row["ending_usd_change"] = (
            row["ending_usd"]
            - baseline["ending_usd"]
        )

        rows.append(row)

    return rows
