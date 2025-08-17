import numpy as np
from typing import List, Tuple

from .projections import IncomeStream


def years_range(current_age: int, horizon_years: int | None, retire_to_age: int | None) -> Tuple[np.ndarray, np.ndarray]:
    """Return arrays of ages and year index based on either horizon_years or retire_to_age."""
    if retire_to_age is not None:
        years = int(max(0, retire_to_age - current_age))
    else:
        years = int(horizon_years or 40)
    idx = np.arange(0, years + 1)
    ages = current_age + idx
    return ages, idx


def income_by_year(ages: np.ndarray, streams: List[IncomeStream]) -> np.ndarray:
    """Build an annual income schedule from IncomeStream rows."""
    income = np.zeros_like(ages, dtype=float)
    for s in streams:
        mask = (ages >= s.start_age) & (ages <= s.end_age)
        income[mask] += s.annual_amount
    return income
