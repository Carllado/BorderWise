# BorderWise V15.1
## Economic Data and Market Intelligence Infrastructure

### 1. Purpose

BorderWise V15.1 introduces historical economic data
acquisition, validation, caching, quantitative analytics,
and integrated market intelligence.

The infrastructure supports future data-informed
financial assessments without automatically replacing
existing household financial assumptions.

### 2. Supported economic indicators

| FRED series | Indicator | Frequency | Units |
|---|---|---|---|
| DEXTAUS | Taiwan dollar | Daily | TWD per USD |
| DEXJPUS | Japanese yen | Daily | JPY per USD |
| DEXINUS | Indian rupee | Daily | INR per USD |
| DEXKOUS | South Korean won | Daily | KRW per USD |
| FEDFUNDS | Federal funds effective rate | Monthly | Percent |
| CPIAUCSL | US consumer price index | Monthly | Index |
| UNRATE | US unemployment rate | Monthly | Percent |
| DGS10 | US 10-year Treasury yield | Daily | Percent |

Data provider: Federal Reserve Economic Data (FRED).

API documentation:
https://fred.stlouisfed.org/docs/api/fred/

### 3. Architecture

- economic_indicators.py: Supported indicator registry.
- fred_client.py: Economic data acquisition.
- economic_data.py: Observation normalization.
- economic_cache.py: Persistent caching and freshness.
- economic_service.py: Retrieval and offline fallback.
- market_analytics.py: Historical quantitative analytics.
- market_intelligence.py: Integrated market snapshots.

The economic infrastructure is independent of the
Streamlit presentation layer and existing financial
simulation engines.

### 4. Authentication

The FRED API key is supplied through the FRED_API_KEY
environment variable.

Credentials must never be committed to Git, included
in experiment reports, or displayed in application logs.

A valid cache can be accessed without an API key.

### 5. Data retrieval and provenance

Retrieval states include:

- network: Newly retrieved observations.
- fresh_cache: Cached data within the freshness policy.
- stale_cache: Older cached data explicitly returned
  under the permitted fallback policy.
- unavailable: No acceptable observations available.

Cache retrieval time and latest economic observation
date are tracked independently.

Unavailable observations are not replaced with
fabricated values.

### 6. Quantitative methodology

Exchange rates are expressed as home currency per USD.

Exchange-rate percentage change:

    100 * (latest_rate / initial_rate - 1)

Home-currency value change against USD:

    100 * (initial_rate / latest_rate - 1)

Logarithmic return:

    log(rate_t / rate_previous)

Annualized historical volatility:

    sample_std(log_returns) * sqrt(252) * 100

Rolling volatility uses 30 valid observation returns.

Historical funding exposure:

    USD obligation * reference exchange rate

Year-over-year CPI inflation:

    100 * (CPI_t / CPI_same_month_previous_year - 1)

Percentage-based indicator changes:

    (latest_percent - previous_percent) * 100

The final expression returns basis points.

### 7. Validation

The V15.1.7 baseline contains 1,072 passing automated
tests, including 282 tests added since V14.3.

The infrastructure has been tested for:

- Indicator validation.
- API response handling.
- Missing and invalid observations.
- Cache freshness and expiration.
- Simulated connection failures.
- Partial and total data unavailability.
- Historical quantitative calculations.
- Integrated market snapshot generation.

### 8. Limitations

Historical statistics are descriptive, not forecasts.

FRED reference exchange rates do not represent
executable bank or remittance quotations.

Transfer spreads, fees, and settlement delays are
excluded from historical funding exposure.

Missing observations can produce irregular return
intervals. The current volatility estimator treats
successive valid observations as successive periods.

The 252-period annualization convention is an
approximation.

Historical volatility has not yet been calibrated
to the existing Monte Carlo simulation horizon.

US CPI is not a university-specific tuition index.

Monthly observation dates represent economic periods
and are not necessarily publication dates.

Historical observations may be revised by providers.
Point-in-time vintage reconstruction is not implemented.

Data completeness measures returned records, not
guaranteed coverage of every expected reporting date.

### 9. Reproduction

Activate the project's Python virtual environment.

Run the complete regression suite:

    python -m pytest -q

Run the historical analytics experiment:

    python demo_market_analytics.py

Run the integrated market intelligence experiment:

    python demo_market_intelligence.py

Run the cached execution experiment:

    env -u FRED_API_KEY python demo_market_intelligence.py

The final command requires suitable previously
cached observations.

### 10. Release boundary

V15.1 does not modify the existing household risk
simulation assumptions or initiate financial
transactions.

The competition submission remains preserved at
tag v14.3.0 on the main branch.

Subsequent development will introduce a dedicated
Market Intelligence dashboard and explicitly
controlled integration with financial assessments.

## V15.2.6 Validation Release

Market Intelligence validation was completed on December 26, 2026.

- 1,310 automated regression tests passed.
- 218 scripted release experiment checks passed.
- Browser acceptance was developer-reported.
- Eight CSV exports passed artifact integrity verification.
- Ten simulated resilience scenarios passed.
- Median warm-cache snapshot construction: 24.551 ms.
- Median chart data preparation: 7.947 ms.
- Zero API client calls during the warm-cache benchmark.
- Competition deployment remains unchanged.

Validation documentation:

- [Experiment summary](../validation/v15_2/experiment_summary.md)
- [Release manifest](../validation/v15_2/release_manifest.json)

The results describe local development validation,
not production availability or predictive accuracy.
