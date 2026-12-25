"""Fictional demonstration profiles for BorderWise."""

from engine.cashflow import CashEvent


def taiwan_student(emergency_cost=2500):
    return {
        "name": "Taiwan to United States",
        "currency": "TWD",
        "initial_home": 1200000,
        "initial_usd": 5000,
        "events": [
            CashEvent(
                "2027-01-02", "Family transfer",
                "transfer", 28000, 32, 0.5, 500
            ),
            CashEvent(
                "2027-01-05", "Quarterly tuition",
                "expense", 27000
            ),
            CashEvent(
                "2027-01-10", "January rent",
                "expense", 1500
            ),
            CashEvent(
                "2027-01-25", "January living expenses",
                "expense", 600
            ),
            CashEvent(
                "2027-02-01", "February rent",
                "expense", 1500
            ),
            CashEvent(
                "2027-02-15", "Emergency expense",
                "expense", emergency_cost
            ),
            CashEvent(
                "2027-02-25", "February living expenses",
                "expense", 600
            ),
            CashEvent(
                "2027-03-01", "Family transfer",
                "transfer", 5000, 32, 0.5, 500
            ),
            CashEvent(
                "2027-03-02", "March rent",
                "expense", 1500
            ),
            CashEvent(
                "2027-03-25", "March living expenses",
                "expense", 600
            )
        ]
    }
