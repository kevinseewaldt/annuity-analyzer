# Structured Note & Annuity Payoff Analyzer

A Python web app that compares structured notes and annuities against a plain
index fund across thousands of simulated market futures.

Financial advisors face a common question: *"Should my client take market risk
in an index fund, or give up some upside for downside protection?"* This tool
puts numbers on that trade-off.

## Features

- **5 products modeled:** Principal-Protected Note, Buffered Note, Fixed Indexed
  Annuity (annual reset), Fixed Annuity, and an Index Fund benchmark
- **Monte Carlo simulation:** up to 25,000 market paths using Geometric Brownian Motion
- **Risk/return statistics:** median return, 5th/95th percentile outcomes, chance of loss
- **Interactive payoff diagrams** and outcome distributions (Altair)
- **Adjustable product terms:** caps, buffers, participation rates, leverage
- **Scenario history** saved to a **SQLite** database with parameterized SQL queries
- **Unit tests** (pytest) verifying every payoff formula against hand calculations

## Tech stack

Python · pandas · NumPy · Streamlit · Altair · SQLite · pytest · Git

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py      # opens in your browser
pytest                    # runs the tests
```

## Project structure

```
app.py                  web interface (Streamlit)
analyzer/products.py    payoff formula for each product
analyzer/simulation.py  Monte Carlo engine + summary statistics
analyzer/database.py    SQLite storage for saved scenarios
tests/test_products.py  unit tests for the payoff math
```

## Sample finding

With default settings (6-year term, 7% expected return, 16% volatility):
the index fund has the highest median return (~39%) but a ~21% chance of losing
money, while the principal-protected note and fixed indexed annuity have a 0%
chance of loss in exchange for capped upside (median ~31% and ~27%).

## Limitations

Simplified educational model. It ignores fees, issuer credit risk, dividends,
early-call features and surrender charges, and assumes returns follow GBM,
which understates crash risk. Not investment advice.
