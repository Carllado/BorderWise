# BorderWise V15.2.6 — Market Intelligence Validation

Date: December 26, 2026

## Executive Summary

V15.2.6 concludes the Market Intelligence dashboard
development milestone through numerical reconciliation,
CSV validation, resilience testing, performance benchmarking,
browser acceptance and repository auditing.

The final regression suite passed 1,310 tests in 42.73 seconds.

Five scripted release experiments passed 218 of 218 checks.
Browser acceptance was separately reported as passed by
the developer.

## Validation Results

| Experiment | Objective | Result |
|---|---|---|
| EXP-V15-015 | Browser acceptance | Developer-reported pass |
| EXP-V15-016 | CSV payload validation | 68/68 |
| EXP-V15-017 | Offline resilience | 60/60 |
| EXP-V15-018 | Numerical reconciliation | 56/56 |
| EXP-V15-019 | Performance benchmarking | 6/6 |
| EXP-V15-020 | Release audit | 28/28 |

## Historical Market Intelligence

Historical period: January 1, 2023 to December 26, 2026.

Supported currencies: TWD, JPY, INR and KRW.

Economic indicators: four foreign exchange series,
federal funds rate, consumer price index,
unemployment rate and 10-year Treasury yield.

| Currency | Latest reference rate | FX change | Annualized volatility |
|---|---:|---:|---:|
| TWD | 33.14 | 7.91% | 5.38% |
| JPY | 161.67 | 23.57% | 9.63% |
| INR | 92.31 | 11.40% | 4.00% |
| KRW | 1341.06 | 5.50% | 9.48% |

These observations are historical reference data,
not executable exchange rates or financial forecasts.

## Performance

| Operation | Runs | Median | P95 |
|---|---:|---:|---:|
| Snapshot construction | 30 | 24.551 ms | 31.782 ms |
| Chart data preparation | 30 | 7.947 ms | 8.861 ms |
| Funding amount changes | 6 | 25.567 ms | 32.663 ms |

The benchmark prepared 21 chart DataFrames and made
zero API client calls under controlled fresh-cache conditions.

## Resilience

Ten simulated integration scenarios passed.

Daily observations use a six-hour fresh-cache TTL.
Monthly observations use a 24-hour fresh-cache TTL.
The default maximum stale-cache age is seven days.

Unavailable observations are not fabricated.

## CSV Validation

Eight CSV exports were validated.
All eight artifact SHA-256 hashes and file sizes matched.

The experiment validated 3,046 exported data rows.

## Repository Integrity

The competition release remains preserved on main.

Development continues on feature/market-intelligence.

Python dependency consistency passed.

The limited tracked-file audit found no suspicious
literal API keys outside test fixtures.

No API key was configured during the audit, so exact
comparison against the actual credential was not exercised.

## Reproduction

From the repository root, activate the Python environment
and ensure the required historical cache is available.

Run:

    python demo_market_csv_validation.py
    python demo_market_resilience.py
    python demo_market_reconciliation.py
    python demo_market_performance.py
    python demo_market_release_audit.py
    python -m pytest -q --tb=short

Raw experiment artifacts remain in the ignored local
economic cache directory.

The release manifest records report hashes and summarized
results, rather than publishing the raw cache.

## Limitations

- Browser acceptance is developer-reported.
- Numerical reconciliation uses cached source observations.
- Performance results describe a local development machine.
- Simulated outages do not establish actual network reliability.
- The audit is not a comprehensive security assessment.
- Actual mobile devices and concurrent users were not tested.
- Historical observations do not establish predictive accuracy.

## Next Milestone

V15.3 will integrate reference foreign exchange observations
into personalized financial planning while preserving manual
assumptions, source provenance and explicit user control.
