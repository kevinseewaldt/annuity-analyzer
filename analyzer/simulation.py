"""
Monte Carlo simulation of market returns.

Instead of guessing ONE future, we generate thousands of possible futures and
see how each product performs across all of them.

Model: Geometric Brownian Motion (GBM), the standard starting model in finance.
Each year's log-return is drawn from a normal distribution, so prices can
never go below zero and long-run returns are skewed the way real markets are.
"""

import numpy as np
import pandas as pd


def simulate_annual_returns(years=6, paths=10_000, expected_return=0.07,
                            volatility=0.16, seed=42):
    """Return an array of shape (paths, years) of simple annual returns.

    expected_return: average yearly return (0.07 = 7%)
    volatility:      yearly standard deviation (0.16 = 16%, roughly the S&P 500)
    seed:            fixes the random numbers so results are repeatable
    """
    rng = np.random.default_rng(seed)
    # GBM drift adjustment: subtract half the variance so the AVERAGE simple
    # return comes out close to expected_return.
    drift = np.log(1 + expected_return) - 0.5 * volatility ** 2
    log_returns = rng.normal(drift, volatility, size=(paths, years))
    return np.exp(log_returns) - 1


def summarize(total_returns: np.ndarray, investment: float) -> dict:
    """Turn thousands of outcomes into the numbers an advisor would look at."""
    ending_values = investment * (1 + total_returns)
    return {
        "Average Return": float(np.mean(total_returns)),
        "Median Return": float(np.median(total_returns)),
        "Worst 5% (5th pct)": float(np.percentile(total_returns, 5)),
        "Best 5% (95th pct)": float(np.percentile(total_returns, 95)),
        "Chance of Loss": float(np.mean(total_returns < 0)),
        "Median Ending Value": float(np.median(ending_values)),
    }


def compare_products(products: dict, annual_returns: np.ndarray, investment: float,
                     params: dict | None = None) -> pd.DataFrame:
    """Run every product through the SAME simulated futures and compare them.

    Using the same futures for every product makes the comparison fair.
    params maps product name -> keyword arguments (caps, buffers, etc.).
    """
    params = params or {}
    rows = []
    for name, payoff in products.items():
        results = payoff(annual_returns, **params.get(name, {}))
        rows.append({"Product": name, **summarize(results, investment)})
    return pd.DataFrame(rows).set_index("Product")
