# BorderWise

### Financial clarity across borders.

![Version](https://img.shields.io/badge/version-13.4-blue)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Tests](https://img.shields.io/badge/tests-790%20passing-brightgreen)
![Framework](https://img.shields.io/badge/framework-Streamlit-red)

**Cross-border financial intelligence for international education.**

Developed for the Global FinTech Challenge 2026.

<p align="center">
  <img src="./assets/branding/borderwise.png" alt="BorderWise" width="120">
</p>

## Live Application & Demonstration

- [Launch BorderWise](https://borderwise.streamlit.app)
- [Watch the Demonstration Video](https://youtu.be/1LETrdcu0l8)

The competition MVP is hosted on Streamlit Community Cloud.
Use fictional or anonymized financial information.

## Overview

BorderWise helps international students and their families understand education affordability, anticipate financial shortfalls and evaluate funding strategies across currencies.

The platform combines financial planning, currency uncertainty, household reserve protection, education investment analysis and financing evaluation.

## Inspiration

During my time at Shoreline Community College, I had the opportunity to interact with students from diverse countries, cultures, and financial backgrounds.

These experiences inspired me to explore the financial challenges associated with cross-border education, particularly exchange-rate fluctuations, transfer delays, tuition deadlines, and unexpected expenses.

BorderWise was developed to help students and families better understand these uncertainties, anticipate financial risks, and make more informed education funding decisions.

## The Problem

International education creates financial challenges beyond tuition:

- Exchange-rate fluctuations
- International transfer fees
- Tuition and housing payment deadlines
- Unexpected emergency expenses
- Household liquidity constraints
- Education financing obligations
- Long-term education investment decisions

A household may have sufficient aggregate savings but still experience a payment shortfall because funds are unavailable in the right currency at the right time.

## Product Experience

### My Financial Plan

1. Create a household financial profile.
2. Customize tuition, expenses, income and transfer schedules.
3. Run a personalized financial assessment.
4. Download a Financial Intelligence Report.

Reports are available in HTML, JSON and CSV formats.

## Financial Intelligence Framework

### PLAN

- Education affordability
- Dual-currency cash flow planning
- Education investment analysis
- Loan amortization and repayment affordability
- Net present value and investment sensitivity

### PROTECT

- Foreign exchange risk
- Monte Carlo financial risk simulation
- Funding-gap Value at Risk and Conditional Value at Risk
- Risk factor attribution
- Macroeconomic stress testing

### OPTIMIZE

- Transfer timing evaluation
- Capital allocation
- Household reserve protection
- Constrained strategy optimization
- Pareto-efficient financial alternatives

## Application Modules

| Module                            | Purpose                                  |
| --------------------------------- | ---------------------------------------- |
| My Financial Plan                 | Personalized customer assessment         |
| Overview                          | Financial position and summary           |
| Currency Risk Lab                 | Exchange-rate and transfer-cost analysis |
| Cash Flow Planner                 | Scheduled financial obligations          |
| Risk Intelligence                 | Probabilistic risk and attribution       |
| Decision Intelligence             | Funding strategy comparison              |
| Macroeconomic Intelligence        | Economic stress scenarios                |
| Education Investment Intelligence | Education pathway economics              |
| Capital Optimization Intelligence | Constrained capital strategies           |
| Education Financing Intelligence  | Loan and repayment analysis              |
| Methodology                       | Model assumptions and limitations        |

## Synthetic Customer Demonstrations

BorderWise includes six synthetic household profiles representing different financial conditions.

| Financial metric       | Deadline-sensitive |  Resilient | Underfunded |
| ---------------------- | -----------------: | ---------: | ----------: |
| Aggregate resources    |            $42,500 | $87,142.86 |  $23,176.47 |
| Base obligations       |            $33,300 |    $33,300 |     $33,300 |
| Structural funding gap |                 $0 |         $0 |  $10,123.53 |
| Scheduled funding gap  |               $700 |         $0 |     $31,700 |
| Modeled financial risk |             66.50% |      0.00% |     100.00% |

Results use illustrative assumptions, 1,000 simulations and random seed 42.

These are synthetic experiments, not empirical forecasts or actual customer data. A simulated probability of zero does not guarantee zero real-world risk.

## Engineering Validation

The V13.4 checkpoint completed:

- 790 passing automated tests
- 23 customer experience and integration tests, included in the total
- 14 developer-reported browser acceptance checks
- Six synthetic household profiles
- Nine standard macroeconomic scenarios
- 18 generated personalized report artifacts

Validation covers financial calculations, accounting consistency, simulation reproducibility, input validation, strategy constraints, reporting and application integration.

Synthetic experiments demonstrate model behavior, not customer adoption or market demand.

## System Architecture

    Household Financial Profile
                |
         Payment Schedule
                |
      Personalized Assessment
                |
      +---------+---------+
      |         |         |
    Cash Flow  Risk    Capital
    Engine     Engine  Optimization
      |         |         |
      +---------+---------+
                |
       Financial Diagnosis
                |
       Household Action Plan
                |
       HTML / JSON / CSV Reports

Advanced analytical laboratories remain available with independent assumptions.

## Technology Stack

- Python 3.12
- Streamlit
- NumPy
- pandas
- Plotly
- pytest
- Git

The current MVP does not require paid financial APIs, bank integrations or a persistent customer database.

## Supported Currencies

| Currency | Description          |
| -------- | -------------------- |
| TWD      | New Taiwan Dollar    |
| JPY      | Japanese Yen         |
| INR      | Indian Rupee         |
| KRW      | South Korean Won     |
| USD      | United States Dollar |

Exchange rates are illustrative or user-defined, not live market quotations.

## Local Installation

Python 3.12 is the validated local development environment.

From the project directory:

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m streamlit run app.py

## Testing

    python -m pip install -r requirements-dev.txt
    python -m pytest tests/ -q

Expected V13.4 regression result:

    790 passed

## Repository Structure

    BorderWise/
    |-- app.py
    |-- engine/
    |-- ui/
    |-- data/
    |-- tests/
    |-- docs/
    |   +-- validation/
    |-- assets/
    |   +-- branding/
    |-- .streamlit/
    |-- requirements.txt
    +-- README.md

## Development Milestones

| Version | Milestone                               |
| ------- | --------------------------------------- |
| V1      | Foreign exchange engine                 |
| V2      | Dual-currency cash flow                 |
| V3      | Interactive dashboard                   |
| V4      | Monte Carlo simulation                  |
| V5      | Decision intelligence                   |
| V6      | Product branding                        |
| V7      | Documentation                           |
| V8      | Advanced risk intelligence              |
| V9      | Macroeconomic intelligence              |
| V10     | Education investment                    |
| V11     | Capital optimization                    |
| V12     | Education financing                     |
| V13     | Unified customer experience and reports |
| V14     | Competition release preparation         |

## Privacy and Limitations

BorderWise is an educational financial decision-support prototype.

- Financial inputs are held in the active application session.
- No bank credentials are required.
- No persistent customer database is implemented.
- Users should enter fictional or anonymized information.
- Downloaded reports contain the financial inputs provided.
- Simulation probabilities depend on modeled assumptions.
- Financial outcomes are not guaranteed.
- Optimization evaluates a finite set of candidate strategies.
- Advanced laboratories retain independent assumptions.
- Loan eligibility and real-world borrowing terms are not verified.
- No financial transactions are executed.

BorderWise is not a substitute for professional financial, investment, lending or tax advice.

## Founder and Developer

**Carl Chu**

Electrical Engineering | University of California, San Diego

Interests: Engineering, quantitative finance, financial technology, risk modeling, and product development.

[LinkedIn](https://www.linkedin.com/in/carl-chu2026/) | [GitHub](https://github.com/Carllado)

## Project Vision

To make cross-border education finance more transparent, understandable and resilient for international families.

**Plan. Protect. Optimize.**
