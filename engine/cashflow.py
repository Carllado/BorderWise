"""
BorderWise V2.0
Deadline-aware, dual-currency cash flow engine.

Home account: home currency
Spending account: USD

Negative USD balances represent projected funding gaps,
not actual authorized bank overdrafts.
"""

from dataclasses import dataclass
from datetime import date
from math import isfinite

from engine.fx import transfer_cost, validate


@dataclass(frozen=True)
class CashEvent:
    date: str
    name: str
    kind: str
    amount: float
    exchange_rate: float | None = None
    markup_pct: float = 0.0
    fixed_fee: float = 0.0

    def __post_init__(self):
        date.fromisoformat(self.date)

        if not self.name.strip():
            raise ValueError("Event name cannot be empty.")

        if self.kind not in {
            "expense",
            "usd_income",
            "home_income",
            "transfer"
        }:
            raise ValueError("Invalid event type.")

        validate(self.amount, "Event amount")
        validate(self.markup_pct, "Markup")
        validate(self.fixed_fee, "Fixed fee")

        if self.kind == "transfer":
            if self.exchange_rate is None:
                raise ValueError("Transfer requires FX rate.")

            validate(
                self.exchange_rate,
                "Exchange rate",
                positive=True
            )

            validate(
                self.amount,
                "Transfer amount",
                positive=True
            )


def project_cashflow(
    initial_home,
    initial_usd,
    events,
    fx_shock_pct=0.0
):
    """Project balances after each scheduled event."""

    validate(initial_home, "Initial home funding")
    validate(initial_usd, "Initial USD funding")

    if not isfinite(fx_shock_pct) or fx_shock_pct <= -100:
        raise ValueError("Invalid FX shock.")

    home = float(initial_home)
    usd = float(initial_usd)

    rows = []
    total_fees = 0.0
    total_expenses = 0.0
    failed_transfers = 0

    # Same-day events preserve their supplied order.
    ordered = sorted(
        events,
        key=lambda event: date.fromisoformat(event.date)
    )

    for event in ordered:
        home_change = 0.0
        usd_change = 0.0
        fees = 0.0
        status = "PROCESSED"
        rate = None

        if event.kind == "expense":
            usd_change = -event.amount
            total_expenses += event.amount

        elif event.kind == "usd_income":
            usd_change = event.amount

        elif event.kind == "home_income":
            home_change = event.amount

        elif event.kind == "transfer":
            rate = event.exchange_rate * (
                1 + fx_shock_pct / 100
            )

            result = transfer_cost(
                event.amount,
                rate,
                event.markup_pct,
                event.fixed_fee
            )

            if result.total_cost > home + 1e-8:
                status = "TRANSFER_FAILED"
                failed_transfers += 1
            else:
                home_change = -result.total_cost
                usd_change = event.amount
                fees = result.total_fees
                total_fees += fees

        home = round(home + home_change, 8)
        usd = round(usd + usd_change, 8)

        rows.append({
            "date": event.date,
            "name": event.name,
            "kind": event.kind,
            "amount": event.amount,
            "exchange_rate": rate,
            "home_change": home_change,
            "usd_change": usd_change,
            "home_balance": home,
            "usd_balance": usd,
            "fees": fees,
            "shortfall": max(0.0, -usd),
            "status": status
        })

    min_usd = min(
        [float(initial_usd)] +
        [row["usd_balance"] for row in rows]
    )

    gaps = [
        row for row in rows
        if row["usd_balance"] < 0
    ]

    return {
        "timeline": rows,
        "ending_home": home,
        "ending_usd": usd,
        "minimum_usd": min_usd,
        "maximum_shortfall": max(0.0, -min_usd),
        "additional_starting_usd": max(0.0, -min_usd),
        "first_shortfall_date": (
            gaps[0]["date"] if gaps else None
        ),
        "shortfall_events": len(gaps),
        "failed_transfers": failed_transfers,
        "total_transfer_fees": total_fees,
        "total_expenses": total_expenses,
        "status": (
            "AT_RISK"
            if gaps or failed_transfers
            else "FUNDED"
        )
    }


def cashflow_stress_test(
    initial_home,
    initial_usd,
    events,
    shocks=None
):
    """Compare liquidity under different FX shocks."""

    if shocks is None:
        shocks = [-10, -5, 0, 5, 10, 15, 20]

    results = []

    for shock in shocks:
        result = project_cashflow(
            initial_home,
            initial_usd,
            events,
            fx_shock_pct=shock
        )

        results.append({
            "shock_pct": shock,
            "ending_home": result["ending_home"],
            "ending_usd": result["ending_usd"],
            "maximum_shortfall": result["maximum_shortfall"],
            "first_shortfall_date": (
                result["first_shortfall_date"]
            ),
            "failed_transfers": result["failed_transfers"],
            "status": result["status"]
        })

    return results
