"""Integrated market intelligence for BorderWise."""

from dataclasses import dataclass
from datetime import date, datetime, timezone

from engine.economic_indicators import (
    get_indicator,
    list_indicators,
)

from engine.economic_service import (
    EconomicDataService,
    EconomicServiceError,
)

from engine.market_analytics import (
    FXStatistics,
    FundingExposure,
    MarketAnalyticsError,
    fx_statistics,
    rolling_fx_volatility,
    funding_exposure,
    year_over_year_inflation,
    rate_change_basis_points,
    positive_number,
)


FX_CURRENCIES = {
    "DEXTAUS": "TWD",
    "DEXJPUS": "JPY",
    "DEXINUS": "INR",
    "DEXKOUS": "KRW",
}


@dataclass(frozen=True)
class IndicatorSnapshot:
    series_id: str
    name: str
    available: bool

    currency: str | None = None
    source: str | None = None
    fetched_at: datetime | None = None
    latest_date: date | None = None
    latest_value: float | None = None

    valid_records: int = 0
    missing_records: int = 0
    completeness: float | None = None

    observation_age_days: int | None = None
    cache_age_seconds: float | None = None

    fx: FXStatistics | None = None
    exposure: FundingExposure | None = None
    rolling_volatility_pct: float | None = None

    yoy_inflation_pct: float | None = None
    yoy_inflation_date: date | None = None

    change_basis_points: float | None = None
    change_date: date | None = None

    warnings: tuple[str, ...] = ()

    history: tuple[tuple[date, float], ...] = ()
    rolling_volatility_history: tuple[
        tuple[date, float], ...
    ] = ()
    inflation_history: tuple[
        tuple[date, float], ...
    ] = ()
    rate_change_history: tuple[
        tuple[date, float], ...
    ] = ()

    @property
    def is_stale(self):
        return self.source == "stale_cache"


@dataclass(frozen=True)
class MarketSnapshot:
    generated_at: datetime
    start_date: date
    end_date: date
    usd_amount: float
    indicators: tuple[IndicatorSnapshot, ...]

    @property
    def available_count(self):
        return sum(
            item.available
            for item in self.indicators
        )

    @property
    def unavailable_count(self):
        return len(self.indicators) - self.available_count

    @property
    def stale_count(self):
        return sum(
            item.is_stale
            for item in self.indicators
        )

    @property
    def coverage(self):
        if not self.indicators:
            return 0.0

        return self.available_count / len(self.indicators)

    @property
    def fx_indicators(self):
        return tuple(
            item for item in self.indicators
            if item.currency is not None
        )

    def get(self, series_id):
        sid = get_indicator(series_id).series_id

        for item in self.indicators:
            if item.series_id == sid:
                return item

        raise KeyError(sid)


class MarketIntelligence:
    """Build independent, provenance-aware market snapshots."""

    def __init__(self, service=None, clock=None):
        self.service = (
            service if service is not None
            else EconomicDataService()
        )

        self.clock = (
            clock if clock is not None
            else lambda: datetime.now(timezone.utc)
        )

    def build_snapshot(
        self,
        start_date,
        end_date,
        usd_amount=27000,
        *,
        force_refresh=False,
        allow_stale=True,
    ):
        amount = positive_number(
            usd_amount, "USD amount"
        )

        def parse_date(value):
            if type(value) is date:
                return value

            if isinstance(value, str):
                parsed = date.fromisoformat(value)

                if parsed.isoformat() == value:
                    return parsed

            raise ValueError("Expected YYYY-MM-DD date.")

        start = parse_date(start_date)
        end = parse_date(end_date)

        if start > end:
            raise ValueError("Invalid observation range.")

        snapshots = []

        for indicator in list_indicators():
            snapshots.append(
                self._build_indicator(
                    indicator,
                    start,
                    end,
                    amount,
                    force_refresh,
                    allow_stale,
                )
            )

        return MarketSnapshot(
            generated_at=self.clock(),
            start_date=start,
            end_date=end,
            usd_amount=amount,
            indicators=tuple(snapshots),
        )

    def _build_indicator(
        self,
        indicator,
        start,
        end,
        amount,
        force_refresh,
        allow_stale,
    ):
        sid = indicator.series_id
        currency = FX_CURRENCIES.get(sid)

        try:
            result = self.service.get_series(
                sid,
                start,
                end,
                force_refresh=force_refresh,
                allow_stale=allow_stale,
            )

        except EconomicServiceError:
            return IndicatorSnapshot(
                series_id=sid,
                name=indicator.name,
                available=False,
                currency=currency,
                warnings=(
                    "Economic observations unavailable.",
                ),
            )

        series = result.series
        now = self.clock()
        warnings = list(result.warnings)

        stats = None
        exposure = None
        rolling = None
        inflation = None
        inflation_date = None
        change = None
        change_date = None

        rolling_history = ()
        inflation_history = ()
        rate_history = ()

        if currency is not None:
            try:
                exposure = funding_exposure(
                    series, amount
                )
            except MarketAnalyticsError:
                warnings.append(
                    "Insufficient funding exposure data."
                )

            try:
                stats = fx_statistics(series)
            except MarketAnalyticsError:
                warnings.append(
                    "Insufficient FX statistics data."
                )

            try:
                rolling_history = rolling_fx_volatility(
                    series, window=30
                )

                rolling = rolling_history[-1][1]
            except MarketAnalyticsError:
                warnings.append(
                    "Insufficient rolling volatility data."
                )

        elif sid == "CPIAUCSL":
            try:
                inflation_history = (
                    year_over_year_inflation(series)
                )

                inflation_date, inflation = (
                    inflation_history[-1]
                )
            except MarketAnalyticsError:
                warnings.append(
                    "Year-over-year inflation unavailable."
                )

        else:
            try:
                rate_history = (
                    rate_change_basis_points(series)
                )

                change_date, change = rate_history[-1]
            except MarketAnalyticsError:
                warnings.append(
                    "Historical rate change unavailable."
                )

        latest = series.latest

        return IndicatorSnapshot(
            series_id=sid,
            name=indicator.name,
            available=latest is not None,
            currency=currency,
            source=result.source.value,
            fetched_at=result.entry.fetched_at,
            latest_date=latest.date if latest else None,
            latest_value=latest.value if latest else None,
            valid_records=series.valid_records,
            missing_records=series.missing_records,
            completeness=series.completeness,
            observation_age_days=(
                result.entry.observation_age_days(
                    now.date()
                )
            ),
            cache_age_seconds=(
                result.entry.age_seconds(now)
            ),
            fx=stats,
            exposure=exposure,
            rolling_volatility_pct=rolling,
            yoy_inflation_pct=inflation,
            yoy_inflation_date=inflation_date,
            change_basis_points=change,
            change_date=change_date,
            warnings=tuple(warnings),
            history=tuple(
                (row.date, float(row.value))
                for row in series.observations
            ),
            rolling_volatility_history=rolling_history,
            inflation_history=inflation_history,
            rate_change_history=rate_history,
        )
