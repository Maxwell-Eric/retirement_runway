import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class IncomeStream:
    name: str
    annual_amount: float
    start_age: int
    end_age: int


def deterministic_path(
    start_balance: float,
    annual_spend: float,
    real_return: float,
    inflation: float,
    ages: np.ndarray,
    income_schedule: np.ndarray,
    withdraw_start_of_year: bool = True,
) -> pd.DataFrame:
    """Deterministic projection using constant real return and inflation."""
    n = len(ages)
    bal = np.zeros(n)
    spend = np.zeros(n)
    inc = income_schedule.copy()

    bal[0] = start_balance
    spend[0] = annual_spend

    for t in range(1, n):
        if withdraw_start_of_year:
            spend[t - 1] = annual_spend * ((1 + inflation) ** (t - 1))
            withdrawal = max(0.0, spend[t - 1] - inc[t - 1])
            bal[t - 1] -= withdrawal
            bal[t - 1] = max(bal[t - 1], 0.0)
            bal[t] = bal[t - 1] * (1 + real_return)
        else:
            bal[t] = bal[t - 1] * (1 + real_return)
            spend[t - 1] = annual_spend * ((1 + inflation) ** (t - 1))
            withdrawal = max(0.0, spend[t - 1] - inc[t - 1])
            bal[t] -= withdrawal
            bal[t] = max(bal[t], 0.0)

    spend[-1] = annual_spend * ((1 + inflation) ** (n - 1))

    df = pd.DataFrame({
        "age": ages,
        "income": inc,
        "spend": spend,
        "balance": bal,
    })
    return df


def monte_carlo(
    start_balance: float,
    annual_spend: float,
    mean_return: float,
    volatility: float,
    inflation: float,
    ages: np.ndarray,
    income_schedule: np.ndarray,
    n_paths: int = 1000,
    withdraw_start_of_year: bool = True,
    seed: int | None = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Monte Carlo with normal annual returns. Returns (percentiles_df, one_sample_df)."""
    rng = np.random.default_rng(seed)
    T = len(ages)
    ret_draws = rng.normal(loc=mean_return, scale=volatility, size=(n_paths, T - 1))

    balances = np.zeros((n_paths, T))
    spends = np.zeros((n_paths, T))
    incomes = np.tile(income_schedule, (n_paths, 1))

    balances[:, 0] = start_balance
    spends[:, 0] = annual_spend

    for t in range(1, T):
        spends[:, t - 1] = annual_spend * ((1 + inflation) ** (t - 1))
        withdrawals = np.maximum(0.0, spends[:, t - 1] - incomes[:, t - 1])

        if withdraw_start_of_year:
            balances[:, t - 1] = np.maximum(0.0, balances[:, t - 1] - withdrawals)
            growth = 1.0 + ret_draws[:, t - 1]
            balances[:, t] = balances[:, t - 1] * growth
        else:
            growth = 1.0 + ret_draws[:, t - 1]
            balances[:, t] = balances[:, t - 1] * growth
            balances[:, t] = np.maximum(0.0, balances[:, t] - withdrawals)

    spends[:, -1] = annual_spend * ((1 + inflation) ** (T - 1))

    # Percentiles
    pct = [5, 10, 25, 50, 75, 90, 95]
    pct_df = pd.DataFrame({"age": ages})
    for p in pct:
        pct_df[f"p{p}"] = np.percentile(balances, p, axis=0)

    # Failure probability by age
    pct_df["failure_prob"] = (balances <= 1e-8).mean(axis=0)

    # One sample path to download
    sample_idx = 0
    sample = pd.DataFrame({
        "age": ages,
        "balance": balances[sample_idx],
        "income": incomes[sample_idx],
        "spend": spends[sample_idx],
    })
    return pct_df, sample
