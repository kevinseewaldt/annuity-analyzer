"""
Payoff rules for each product.

Every function takes the market path an investor experienced and returns the
investor's TOTAL return over the term as a decimal (0.25 = +25%, -0.10 = -10%).

These are simplified, textbook versions of real products. Real contracts add
fees, issuer credit risk, early-call features and surrender charges.
"""

import numpy as np


def index_fund(annual_returns: np.ndarray) -> np.ndarray:
    """Benchmark: invest directly in the market index and hold for the full term.

    annual_returns has shape (paths, years). Each row is one possible future.
    Returns are compounded: (1 + r1) * (1 + r2) * ... - 1
    """
    return np.prod(1 + annual_returns, axis=1) - 1


def principal_protected_note(annual_returns, participation=0.80, cap=0.40, fee=0.0):
    """Principal-Protected Note (PPN).

    - If the market goes up, you get `participation` times the gain, up to `cap`.
    - If the market goes down, you get your money back (0% return).
    """
    market = index_fund(annual_returns)
    gain = participation * market
    result = np.clip(gain, 0.0, cap)
    return apply_annual_fee(result, fee, annual_returns.shape[1])


def buffered_note(annual_returns, buffer=0.10, cap=0.30, upside_leverage=1.0, fee=0.0):
    """Buffered Note.

    - Market up: you get the gain (times leverage), up to `cap`.
    - Market down by less than `buffer`: you lose nothing.
    - Market down by more than `buffer`: you lose only the amount past the buffer.
      Example with a 10% buffer: market -25% -> you lose 15%.
    """
    market = index_fund(annual_returns)
    upside = np.minimum(market * upside_leverage, cap)
    downside = np.minimum(market + buffer, 0.0)
    result = np.where(market >= 0, upside, downside)
    return apply_annual_fee(result, fee, annual_returns.shape[1])


def fixed_indexed_annuity(annual_returns, cap=0.08, participation=1.0, floor=0.0, fee=0.0):
    """Fixed Indexed Annuity (FIA) with an annual reset.

    Each year is judged separately ("annual point-to-point"):
      credited = participation * market return that year,
                 never below `floor` (usually 0%) and never above `cap`.
    Credited years then compound. Bad years count as 0%, not as losses.
    """
    credited = np.clip(participation * annual_returns, floor, cap)
    result = np.prod(1 + credited, axis=1) - 1
    return apply_annual_fee(result, fee, annual_returns.shape[1])


def fixed_annuity(annual_returns, rate=0.045):
    """Fixed annuity: a guaranteed rate every year, no matter what the market does."""
    years = annual_returns.shape[1]
    total = (1 + rate) ** years - 1
    return np.full(annual_returns.shape[0], total)


# One place listing every product, so the app and the tests can loop over them.

def apply_annual_fee(total_return, annual_fee, years):
    """Take a fee out of the investment every year.

    Example: +30% over 6 years with a 1% annual fee
    -> 1.30 * 0.99^6 - 1 = about +22.4%
    """
    return (1+total_return) * (1 - annual_fee) ** years - 1
PRODUCTS = {
    "Index Fund (benchmark)": index_fund,
    "Principal-Protected Note": principal_protected_note,
    "Buffered Note": buffered_note,
    "Fixed Indexed Annuity": fixed_indexed_annuity,
    "Fixed Annuity": fixed_annuity,
}
