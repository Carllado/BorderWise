"""BorderWise V8.3 synthetic customer portfolio."""

from dataclasses import replace

from data.demo_profiles import taiwan_student
from engine.cashflow import CashEvent
from engine.monte_carlo import SimulationConfig


def build_customer(
    customer_id,
    name,
    currency,
    initial_home,
    initial_usd,
    rate,
    fee,
    expected_driver,
    first_transfer=28000,
    scholarship=0,
    config=None
):
    events = []

    transfer_count = 0

    for event in taiwan_student()["events"]:

        if event.kind == "transfer":
            transfer_count += 1

            event = replace(
                event,
                exchange_rate=rate,
                fixed_fee=fee
            )

            if transfer_count == 1:
                event = replace(
                    event,
                    amount=first_transfer
                )

        events.append(event)

    if scholarship:
        events.append(
            CashEvent(
                "2027-01-01",
                "Education scholarship",
                "usd_income",
                scholarship
            )
        )

    return {
        "customer_id": customer_id,
        "name": name,
        "currency": currency,
        "initial_home": initial_home,
        "initial_usd": initial_usd,
        "events": tuple(events),
        "expected_driver": expected_driver,
        "config": config or SimulationConfig()
    }


def customer_portfolio():
    return [
        build_customer(
            "CUS-001",
            "Deadline-sensitive student",
            "TWD",
            1200000,
            5000,
            32,
            500,
            "Transfer delays"
        ),

        build_customer(
            "CUS-002",
            "Currency-sensitive student",
            "JPY",
            5050000,
            5000,
            150,
            2000,
            "Currency uncertainty",
            config=SimulationConfig(
                fx_std_pct=8,
                emergency_probability=0.05,
                max_transfer_delay=0
            )
        ),

        build_customer(
            "CUS-003",
            "Emergency-sensitive student",
            "INR",
            3200000,
            5000,
            85,
            1000,
            "Emergency expenses",
            config=SimulationConfig(
                fx_std_pct=2,
                emergency_probability=0.40,
                max_transfer_delay=0
            )
        ),

        build_customer(
            "CUS-004",
            "Financially resilient student",
            "KRW",
            80000000,
            30000,
            1400,
            15000,
            None
        ),

        build_customer(
            "CUS-005",
            "Scholarship-supported student",
            "TWD",
            900000,
            5000,
            32,
            500,
            None,
            first_transfer=18000,
            scholarship=10000
        ),

        build_customer(
            "CUS-006",
            "Structurally underfunded student",
            "INR",
            1800000,
            2000,
            85,
            1000,
            "Structural funding deficit"
        )
    ]
