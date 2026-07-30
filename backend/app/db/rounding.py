"""Shared rounding helpers for money and share-quantity values.

Per planning/PLAN.md §14 (open question on float drift for REAL columns):
cash/price values are rounded to 2 decimal places, and fractional share
quantities are rounded to 6 decimal places. Centralized here so trade
execution, avg-cost recalculation, and any AI-driven trade math all agree
on the same convention instead of rounding inconsistently inline.
"""

MONEY_DECIMALS = 2
QUANTITY_DECIMALS = 6


def round_money(value: float) -> float:
    """Round a currency or price value to 2 decimal places."""
    return round(value, MONEY_DECIMALS)


def round_quantity(value: float) -> float:
    """Round a (possibly fractional) share quantity to 6 decimal places."""
    return round(value, QUANTITY_DECIMALS)
