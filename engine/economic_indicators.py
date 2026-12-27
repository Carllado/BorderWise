"""Economic indicator definitions for BorderWise.

All exchange rates use home currency units per USD.
External observations are reference data, not executable
exchange rates or financial forecasts.
"""

from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class EconomicIndicator:
    series_id: str
    name: str
    category: str
    frequency: str
    unit: str
    currency: str | None = None
    source: str = "FRED"

    @property
    def source_url(self) -> str:
        return (
            "https://fred.stlouisfed.org/series/"
            + self.series_id
        )


INDICATORS = MappingProxyType({
    "DEXTAUS": EconomicIndicator(
        "DEXTAUS",
        "Taiwan Dollar",
        "exchange_rate",
        "daily",
        "TWD per USD",
        "TWD",
    ),
    "DEXJPUS": EconomicIndicator(
        "DEXJPUS",
        "Japanese Yen",
        "exchange_rate",
        "daily",
        "JPY per USD",
        "JPY",
    ),
    "DEXINUS": EconomicIndicator(
        "DEXINUS",
        "Indian Rupee",
        "exchange_rate",
        "daily",
        "INR per USD",
        "INR",
    ),
    "DEXKOUS": EconomicIndicator(
        "DEXKOUS",
        "Korean Won",
        "exchange_rate",
        "daily",
        "KRW per USD",
        "KRW",
    ),
    "FEDFUNDS": EconomicIndicator(
        "FEDFUNDS",
        "Federal Funds Effective Rate",
        "interest_rate",
        "monthly",
        "percent",
    ),
    "CPIAUCSL": EconomicIndicator(
        "CPIAUCSL",
        "US Consumer Price Index",
        "inflation",
        "monthly",
        "index",
    ),
    "UNRATE": EconomicIndicator(
        "UNRATE",
        "US Unemployment Rate",
        "labor_market",
        "monthly",
        "percent",
    ),
    "DGS10": EconomicIndicator(
        "DGS10",
        "US 10-Year Treasury Yield",
        "interest_rate",
        "daily",
        "percent",
    ),
})


def get_indicator(series_id: str) -> EconomicIndicator:
    """Return a registered economic indicator."""
    if not isinstance(series_id, str):
        raise TypeError("Series ID must be a string.")

    normalized = series_id.strip().upper()

    if normalized not in INDICATORS:
        raise ValueError(
            f"Unsupported economic series: {normalized}"
        )

    return INDICATORS[normalized]


def list_indicators(
    category: str | None = None,
) -> tuple[EconomicIndicator, ...]:
    """Return all indicators or filter by category."""
    return tuple(
        indicator
        for indicator in INDICATORS.values()
        if category is None
        or indicator.category == category
    )


def get_fx_indicator(currency: str) -> EconomicIndicator:
    """Find the registered FX series for a currency."""
    if not isinstance(currency, str):
        raise TypeError("Currency must be a string.")

    normalized = currency.strip().upper()

    for indicator in list_indicators("exchange_rate"):
        if indicator.currency == normalized:
            return indicator

    raise ValueError(
        f"Unsupported FX currency: {normalized}"
    )
