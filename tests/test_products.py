"""
Tests check the payoff math against hand-calculated answers.

Run with:  pytest
"""

import numpy as np
import pytest

from analyzer.products import (
    apply_annual_fee,
    buffered_note,
    fixed_annuity,
    fixed_indexed_annuity,
    index_fund,
    principal_protected_note,
)


def one_year(total_return):
    """A single 1-year path with the given market return."""
    return np.array([[total_return]])


def test_index_fund_compounds():
    # +10% then +10% = +21%, not +20%
    assert index_fund(np.array([[0.10, 0.10]]))[0] == pytest.approx(0.21)


def test_ppn_protects_principal():
    assert principal_protected_note(one_year(-0.30))[0] == 0.0


def test_ppn_participation_and_cap():
    assert principal_protected_note(one_year(0.20), participation=0.80, cap=0.40)[0] == pytest.approx(0.16)
    assert principal_protected_note(one_year(0.90), participation=0.80, cap=0.40)[0] == pytest.approx(0.40)


@pytest.mark.parametrize("market, expected", [
    (0.20, 0.20),    # gain under the cap
    (0.50, 0.30),    # gain capped at 30%
    (-0.05, 0.0),    # loss absorbed by the 10% buffer
    (-0.25, -0.15),  # only the loss beyond the buffer is passed on
])
def test_buffered_note(market, expected):
    assert buffered_note(one_year(market), buffer=0.10, cap=0.30)[0] == pytest.approx(expected)


def test_fia_never_loses_and_caps_each_year():
    # Years: +20% (capped to 8%), -30% (floored to 0%), +5%
    path = np.array([[0.20, -0.30, 0.05]])
    expected = 1.08 * 1.00 * 1.05 - 1
    assert fixed_indexed_annuity(path, cap=0.08)[0] == pytest.approx(expected)


def test_fixed_annuity_ignores_market():
    paths = np.array([[0.50, -0.50], [-0.20, 0.10]])
    result = fixed_annuity(paths, rate=0.05)
    assert result == pytest.approx([1.05 ** 2 - 1] * 2)

def test_annual_fee_reduces_return():
    # +30% over 6 years with a 1% yearly fee
    expected = 1.30 * 0.99 ** 6 - 1
    assert apply_annual_fee(0.30, 0.01, 6) == pytest.approx(expected)

def test_zero_fee_changes_nothing():
    assert apply_annual_fee(0.30, 0.0, 6) == pytest.approx(0.30)
