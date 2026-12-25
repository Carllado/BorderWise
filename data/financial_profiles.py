"""BorderWise V13.1 financial profile adapters."""

from engine.financial_profile import CustomerProfile
from data.customer_profiles import customer_portfolio


def from_existing_customer(customer):

    events = tuple(customer["events"])

    first_transfer = next(
        event
        for event in sorted(events, key=lambda e: e.date)
        if event.kind == "transfer"
    )

    return CustomerProfile(
        name=customer["name"],
        currency=customer["currency"],
        initial_home=customer["initial_home"],
        initial_usd=customer["initial_usd"],

        exchange_rate=first_transfer.exchange_rate,
        markup_pct=first_transfer.markup_pct,
        fixed_fee=first_transfer.fixed_fee,

        minimum_home_reserve=(
            3125 * first_transfer.exchange_rate
        ),

        start_date="2027-01-01",
        end_date="2027-03-31",

        events=events,
        risk_config=customer["config"]
    )


def demo_financial_profiles():

    return {
        customer["customer_id"]: from_existing_customer(customer)
        for customer in customer_portfolio()
    }


def default_financial_profile():

    return demo_financial_profiles()["CUS-001"]
