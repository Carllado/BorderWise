<div align="center">

<img src="assets/branding/borderwise.svg" width="90" alt="BorderWise logo">

# BorderWise

### Financial clarity across borders.

Cross-border financial intelligence for
international students and their families.

![Version](https://img.shields.io/badge/version-6.0.0-2563EB)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B)
![Tests](https://img.shields.io/badge/tests-123%20passing-16A34A)

Global FinTech Challenge 2026

</div>

---

## Overview

BorderWise is a financial risk analysis and decision
support platform designed for international students
and families managing education expenses across
multiple currencies.

It combines foreign exchange analysis, dual-currency
cash flow modeling, Monte Carlo simulation and
financial strategy comparison to help users identify
potential funding gaps before important payment
deadlines.

Rather than attempting to predict future exchange
rates, BorderWise evaluates financial resilience
under uncertain conditions.

## The Problem

International students face financial challenges
that conventional budgeting tools do not fully address:

- Exchange-rate fluctuations.
- International transfer fees and currency markups.
- Differences between available savings and accessible
  local-currency liquidity.
- Tuition and housing payment deadlines.
- Unexpected emergency expenses.
- Delays in international money transfers.

A family may have sufficient total savings while
a student still experiences a temporary funding gap.

BorderWise was developed to explore this distinction.

## Core Features

| Module | Function |
|---|---|
| Financial Overview | Summarizes financial exposure and projected liquidity |
| Currency Risk Lab | Evaluates exchange rates, transfer costs and funding thresholds |
| Cash Flow Planner | Models chronological dual-currency financial events |
| Risk Intelligence | Simulates uncertain financial outcomes |
| Decision Intelligence | Compares financial interventions and trade-offs |
| Methodology | Documents assumptions and analytical limitations |

## Reference Demonstration

An illustrative Taiwan-to-United States student
funding scenario was evaluated using 10,000
Monte Carlo simulations per strategy.

Random seed: 42.

| Financial strategy | Combined modeled risk |
|---|---:|
| Baseline funding plan | 69.36% |
| Transfer seven days earlier | 16.70% |
| Additional USD 2,500 reserve | 63.98% |
| Additional USD 5,000 reserve | 63.55% |
| Earlier transfer and USD 2,500 reserve | 1.46% |

The combined intervention reduced modeled risk
by 67.90 percentage points.

The P95 modeled liquidity gap decreased from
USD 23,500 to USD 0.

These results are specific to the illustrative
profile and simulation assumptions. They are not
empirically calibrated forecasts, guarantees or
evidence of real-world financial performance.

## Financial Modeling

### Foreign Exchange Risk

The FX engine evaluates:

- Currency conversion.
- Effective exchange rates.
- Transfer markups and fixed fees.
- Break-even exchange rates.
- Funding coverage.
- Exchange-rate sensitivity.

### Dual-Currency Cash Flow

The cash flow engine tracks home-currency savings
and accessible USD liquidity separately.

Financial events are processed chronologically,
including income, expenses and currency transfers.

The engine identifies:

- First funding gap.
- Maximum liquidity shortfall.
- Failed transfers.
- Remaining home-currency funding.
- Additional starting USD liquidity.

### Monte Carlo Simulation

The probabilistic engine evaluates uncertainty in:

- Exchange-rate shocks.
- Emergency expense occurrence and magnitude.
- International transfer delays.

Outputs include shortage probabilities, transfer
failure probabilities and funding-gap percentiles.

### Financial Decision Intelligence

The strategy engine compares alternative transfer
schedules and additional accessible USD reserves.

Common random draws are used across strategies
to support consistent comparisons.

Pareto analysis evaluates trade-offs between:

- Combined modeled financial risk.
- Additional USD capital.
- Transfer advancement days.

## System Architecture

```mermaid
flowchart TD
    A[Financial Profile] --> B[FX Risk Engine]
    A --> C[Cash Flow Engine]
    B --> C
    C --> D[Monte Carlo Engine]
    D --> E[Decision Intelligence]
    B --> F[Streamlit Dashboard]
    C --> F
    D --> F
    E --> F
```

## Technology Stack

- Python 3.12
- Streamlit
- NumPy
- pandas
- Plotly
- pytest
- Git

## Supported Currency Profiles

- Taiwan Dollar - TWD
- Japanese Yen - JPY
- Indian Rupee - INR
- South Korean Won - KRW

The destination currency is USD.

Default exchange rates and financial profiles
are illustrative rather than live market data.

## Local Installation

Clone this repository and enter its directory.

Create a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Launch BorderWise:

```bash
python -m streamlit run app.py
```

Open the local URL displayed in Terminal.

## Testing

Run the automated regression suite:

```bash
python -m pytest tests/ -v
```

Version 6.0.0 passed 123 automated tests covering
financial calculations, input validation,
cash flow modeling, simulation reproducibility,
strategy comparisons and dashboard behavior.

## Repository Structure

```text
BorderWise/
├── app.py
├── engine/
│   ├── fx.py
│   ├── cashflow.py
│   ├── monte_carlo.py
│   └── decision.py
├── data/
│   └── demo_profiles.py
├── ui/
│   ├── branding.py
│   ├── risk_intelligence.py
│   └── decision_intelligence.py
├── tests/
├── assets/
├── docs/
├── .streamlit/
└── requirements.txt
```

## Development Milestones

| Version | Milestone |
|---|---|
| V1.0 | Foreign exchange risk engine |
| V2.0 | Dual-currency cash flow engine |
| V3.0 | Interactive financial dashboard |
| V4.0 | Monte Carlo risk intelligence |
| V5.0 | Financial decision intelligence |
| V6.0 | Product branding and presentation |

## Limitations

BorderWise is an educational financial technology
prototype.

- Exchange-rate assumptions are not calibrated forecasts.
- Emergency expense and transfer-delay distributions
  are illustrative.
- The model simplifies banking and transfer processes.
- Additional USD reserves are assumed to be accessible.
- Earlier transfers may have practical costs or constraints.
- No real bank accounts or payment systems are connected.
- Simulation results do not guarantee future outcomes.

BorderWise does not execute financial transactions
or provide personalized investment advice.

## Founder and Developer

**Carl Chu**

Electrical Engineering undergraduate  
University of California, San Diego

BorderWise was inspired by firsthand experience
with international education expenses, currency
conversion and cross-border financial planning.

- GitHub: https://github.com/Carllado
- LinkedIn: https://www.linkedin.com/in/carl-chu2026/

## Project Vision

Make cross-border financial uncertainty more
understandable, measurable and manageable.

**Understand your exposure.
Anticipate funding gaps.
Evaluate your options.**

