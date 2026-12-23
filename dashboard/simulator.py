"""Scenario estimates from one campaign's held-out spending curve."""

from decimal import Decimal
from math import isfinite
from numbers import Integral

import numpy as np
import pandas as pd


def simulate(curve: pd.DataFrame, *, audience, budget, cost, margin, target) -> dict:
    """Estimate two-week incremental revenue and profit at affordable coverage.

    Budget and cost are dollars. Margin and target are fractions. The input
    curve contains one email from src.uplift.evaluate_uplift.
    """
    if isinstance(audience, bool) or not isinstance(audience, Integral) or audience < 0:
        raise ValueError("Audience must be a nonnegative whole number.")
    audience = int(audience)
    if not all(isfinite(value) for value in (budget, cost, margin, target)):
        raise ValueError("Scenario inputs must be finite.")
    if budget < 0 or cost < 0 or not 0 <= margin <= 1 or not 0 <= target <= 1:
        raise ValueError("Use nonnegative costs and fractions between 0 and 1.")

    if curve["segment"].nunique() != 1 or curve["segment"].isna().any():
        raise ValueError("Select exactly one campaign.")
    fractions = curve["fraction"].to_numpy(dtype=float)
    lift = curve["spend_lift"].to_numpy(dtype=float)
    if not (
        fractions[0] == 0 and fractions[-1] == 1
        and (np.diff(fractions) > 0).all() and np.isfinite(lift).all()
    ):
        raise ValueError("Provide finite lifts with increasing coverage from 0 to 1.")

    # 0.29 / 0.01 can round below 29 with binary floats. Keep whole contacts.
    funds, price = Decimal(str(budget)), Decimal(str(cost))
    contacts = int(audience * Decimal(str(target)))
    if contacts * price > funds:
        contacts = int(funds // price)
    coverage = contacts / audience if audience else 0.0
    expense = contacts * price

    # Lift is a mean over everyone selected so far. Convert it to cumulative
    # gain per eligible customer before interpolating between evaluated cutoffs.
    gain = np.interp(coverage, fractions, fractions * lift)
    revenue = float(gain * audience)
    # Random selection has the same expected lift per contact as the full pool.
    random_revenue = float(lift[-1] * contacts)
    margin = float(margin)
    return {
        "contacts": contacts,
        "coverage": coverage,
        "spend": float(expense),
        "unused_budget": float(funds - expense),
        "incremental_revenue": revenue,
        "profit": revenue * margin - float(expense),
        "random_revenue": random_revenue,
        "random_profit": random_revenue * margin - float(expense),
    }
