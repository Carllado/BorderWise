# BorderWise V15.1 Validation Summary

## Experimental environment

- Platform: macOS
- Python: 3.12.0
- pytest: 9.2.0
- Development branch: feature/market-intelligence
- Competition baseline: v14.3.0

## Regression test progression

| Version | New tests | Total passing |
|---|---:|---:|
| V14.3 | Baseline | 790 |
| V15.1.1 | 30 | 820 |
| V15.1.2 | 48 | 868 |
| V15.1.3 | 43 | 911 |
| V15.1.4 | 41 | 952 |
| V15.1.5 | 31 | 983 |
| V15.1.6 | 46 | 1029 |
| V15.1.7 | 43 | 1072 |

Total new automated tests: 282.

## EXP-V15-001

FRED economic data connectivity.

- Indicators passed: 8/8
- Pass rate: 100%

## EXP-V15-005

Economic retrieval and resilience.

| Scenario | Passed |
|---|---:|
| Cold start | 8/8 |
| Fresh cache | 8/8 |
| Expired cache refresh | 8/8 |
| Simulated network outage | 8/8 |
| Excessively old cache | 8/8 |
| Empty cache offline | 8/8 |

Total: 48/48.

## EXP-V15-006

Historical quantitative market analysis.

Requested observation window:
2023-01-01 through 2026-12-26.

Latest FX observation: 2026-12-18.

Illustrative USD payment: 27000.

| Currency | Annualized volatility | Recent rolling volatility |
|---|---:|---:|
| TWD | 5.3781% | 3.7812% |
| JPY | 9.6341% | 4.6671% |
| INR | 3.9990% | 5.6671% |
| KRW | 9.4771% | 9.6533% |

### Historical funding exposure

| Currency | Initial cost | Latest cost | Additional cost |
|---|---:|---:|---:|
| TWD | 829170 | 894780 | 65610 |
| JPY | 3532410 | 4365090 | 832680 |
| INR | 2237220 | 2492370 | 255150 |
| KRW | 34319700 | 36208620 | 1888920 |

Amounts are denominated in the respective home
currencies and exclude transfer fees.

Indicators passed: 8/8.

## EXP-V15-007

Integrated Market Intelligence.

Experiment timestamp: 2026-12-27 UTC.

| Metric | Result |
|---|---:|
| Available indicators | 8 |
| Unavailable indicators | 0 |
| Stale cache entries | 0 |
| Valid observations | 5100 |
| Missing observations | 218 |
| Indicator availability | 100% |
| Returned-record completeness | 95.90% |
| Cached snapshot generation | 27.145 ms |
| Cached generation without API key | 25.628 ms |

Both integrated executions passed.

These are individual measured execution times,
not statistically benchmarked latency guarantees.

## Final V15.1.7 regression

- Passed: 1072
- Failed: 0
- Execution time: 33.51 seconds

## Interpretation

These results demonstrate successful software
integration and historical analytical calculations.

They do not establish predictive accuracy,
investment performance, or future household
financial outcomes.

Economic values are recorded from the developer's
retrieved FRED dataset and terminal output.

The API-key-independent experiment demonstrates
cached operation. Simulated outage tests provide
separate validation of failure handling.
