# app.py
# Streamlit Retirement Runway — Monte Carlo & Deterministic Planner
# ---------------------------------------------------------------
# Features
# - Inputs: starting balance, annual spend, inflation, expected return, volatility,
#   retirement length (years or to age), extra income streams with start/stop age.
# - Deterministic projection and Monte Carlo simulation.
# - Interactive Plotly charts: balance over time, percentile bands, failure probability.
# - Editable income table, scenario presets, CSV download of one simulation.
#
# How to run locally:
#   1) pip install streamlit plotly numpy pandas
#   2) streamlit run app.py

import math
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --------------------- Utilities ---------------------
@dataclass
class IncomeStream:
    name: str
    annual_amount: float
    start_age: int
    end_age: int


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
    income = np.zeros_like(ages, dtype=float)
    for s in streams:
        mask = (ages >= s.start_age) & (ages <= s.end_age)
        income[mask] += s.annual_amount
    return income


def deterministic_path(
    start_balance: float,
    annual_spend: float,
    real_return: float,
    inflation: float,
    ages: np.ndarray,
    income_schedule: np.ndarray,
    withdraw_start_of_year: bool = True,
) -> pd.DataFrame:
    """Compute a single deterministic projection using constant real return and inflation.
    Conventions: returns compounded annually; spending inflates annually.
    """
    n = len(ages)
    bal = np.zeros(n)
    spend = np.zeros(n)
    inc = income_schedule.copy()

    bal[0] = start_balance
    spend[0] = annual_spend

    for t in range(1, n):
        # Previous year adjustments
        if withdraw_start_of_year:
            # Real spending grows with inflation
            spend[t - 1] = annual_spend * ((1 + inflation) ** (t - 1))
            # Withdraw net of income first
            withdrawal = max(0.0, spend[t - 1] - inc[t - 1])
            bal[t - 1] -= withdrawal
            bal[t - 1] = max(bal[t - 1], 0.0)
            # Grow what's left
            bal[t] = bal[t - 1] * (1 + real_return)
        else:
            # Grow first
            bal[t] = bal[t - 1] * (1 + real_return)
            # Then spend
            spend[t - 1] = annual_spend * ((1 + inflation) ** (t - 1))
            withdrawal = max(0.0, spend[t - 1] - inc[t - 1])
            bal[t] -= withdrawal
            bal[t] = max(bal[t], 0.0)

    # last period spend inflation update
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
    """Run Monte Carlo simulation with lognormal/normal approx of annual returns.
    Returns (percentiles_df, sample_path_df)
    """
    rng = np.random.default_rng(seed)
    T = len(ages)
    ret_draws = rng.normal(loc=mean_return, scale=volatility, size=(n_paths, T - 1))

    balances = np.zeros((n_paths, T))
    spends = np.zeros((n_paths, T))
    incomes = np.tile(income_schedule, (n_paths, 1))

    balances[:, 0] = start_balance
    spends[:, 0] = annual_spend

    for t in range(1, T):
        # inflation-adjusted spend level this period
        spends[:, t - 1] = annual_spend * ((1 + inflation) ** (t - 1))
        withdrawals = np.maximum(0.0, spends[:, t - 1] - incomes[:, t - 1])

        if withdraw_start_of_year:
            balances[:, t - 1] = np.maximum(0.0, balances[:, t - 1] - withdrawals)
            growth = 1.0 + ret_draws[:, t - 1]
            balances[:, t] = balances[:, t - 1] * np.maximum(0.0, growth)
        else:
            growth = 1.0 + ret_draws[:, t - 1]
            balances[:, t] = balances[:, t - 1] * np.maximum(0.0, growth)
            balances[:, t] = np.maximum(0.0, balances[:, t] - withdrawals)

    # last period spend inflation update for display
    spends[:, -1] = annual_spend * ((1 + inflation) ** (T - 1))

    # Percentiles
    pct = [5, 10, 25, 50, 75, 90, 95]
    pct_df = pd.DataFrame({"age": ages})
    for p in pct:
        pct_df[f"p{p}"] = np.percentile(balances, p, axis=0)

    # Failure probability by year (balance == 0)
    fail_prob = (balances <= 1e-8).mean(axis=0)
    pct_df["failure_prob"] = fail_prob

    # one sample path to download
    sample_idx = 0
    sample = pd.DataFrame({
        "age": ages,
        "balance": balances[sample_idx],
        "income": incomes[sample_idx],
        "spend": spends[sample_idx],
    })
    return pct_df, sample

# --------------------- UI ---------------------
st.set_page_config(page_title="Retirement Runway Planner", layout="wide")
st.title("🏖️ Retirement Runway — Interactive Monte Carlo Planner")

with st.sidebar:
    st.header("Assumptions & Inputs")
    colA, colB = st.columns(2)
    with colA:
        current_age = st.number_input("Current age", min_value=18, max_value=100, value=49)
        start_balance = st.number_input("Starting portfolio ($)", min_value=0.0, step=1000.0, value=800000.0, format="%0.2f")
        annual_spend = st.number_input("Annual spending ($, today)", min_value=0.0, step=1000.0, value=50000.0, format="%0.2f")
        horizon_mode = st.selectbox("Horizon mode", ["Years", "To age"], index=0)
    with colB:
        exp_return = st.slider("Expected annual return (%)", -5.0, 15.0, 5.0, step=0.1) / 100.0
        volatility = st.slider("Return volatility (stdev, %)", 0.0, 30.0, 12.0, step=0.5) / 100.0
        inflation = st.slider("Inflation (%)", 0.0, 10.0, 2.5, step=0.1) / 100.0
        withdraw_timing = st.selectbox("Withdrawal timing", ["Start of year", "End of year"], index=0)

    if horizon_mode == "Years":
        horizon_years = st.slider("Retirement horizon (years)", 5, 60, 35)
        retire_to_age = None
    else:
        retire_to_age = st.slider("Plan to age", current_age + 5, 110, 95)
        horizon_years = None

    st.markdown("---")
    st.subheader("Income Streams")
    st.caption("Add Social Security, pensions, annuities, rental income, etc.")
    default_income = pd.DataFrame([
        {"name": "Social Security", "annual_amount": 24000, "start_age": max(62, current_age), "end_age": 110},
    ])
    income_df = st.data_editor(
        default_income,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "name": st.column_config.TextColumn("Name"),
            "annual_amount": st.column_config.NumberColumn("Annual Amount ($)", step=1000, format="%d"),
            "start_age": st.column_config.NumberColumn("Start Age", min_value=current_age, max_value=110),
            "end_age": st.column_config.NumberColumn("End Age", min_value=current_age, max_value=110),
        },
        key="income_table",
    )

    n_sims = st.slider("Monte Carlo paths", 200, 5000, 2000, step=100)
    seed = st.number_input("Random seed (optional)", min_value=0, max_value=10_000_000, value=42)

    st.markdown("---")
    st.subheader("Presets")
    preset = st.selectbox("Quick scenarios", ["Custom", "Conservative", "Base Case", "Aggressive"], index=1)
    if preset != "Custom":
        if preset == "Conservative":
            exp_return, volatility = 0.035, 0.10
        elif preset == "Base Case":
            exp_return, volatility = 0.05, 0.12
        elif preset == "Aggressive":
            exp_return, volatility = 0.07, 0.18
        st.info(f"Preset applied — Return: {exp_return*100:.1f}%, Vol: {volatility*100:.1f}%")

# Build ages and income schedule
ages, idx = years_range(current_age, horizon_years, retire_to_age)
streams = [IncomeStream(r.name, float(r.annual_amount), int(r.start_age), int(r.end_age))
           for r in income_df.itertuples(index=False)]
inc_sched = income_by_year(ages, streams)

# Deterministic path
with st.spinner("Calculating..."):
    deterministic = deterministic_path(
        start_balance=start_balance,
        annual_spend=annual_spend,
        real_return=exp_return,
        inflation=inflation,
        ages=ages,
        income_schedule=inc_sched,
        withdraw_start_of_year=(withdraw_timing == "Start of year"),
    )

# Monte Carlo
pct_df, sample_df = monte_carlo(
    start_balance=start_balance,
    annual_spend=annual_spend,
    mean_return=exp_return,
    volatility=volatility,
    inflation=inflation,
    ages=ages,
    income_schedule=inc_sched,
    n_paths=n_sims,
    withdraw_start_of_year=(withdraw_timing == "Start of year"),
    seed=int(seed),
)

# --------------------- Charts ---------------------
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Portfolio Balance Over Time — Monte Carlo Bands")
    fig = go.Figure()
    # Add percentile bands (shaded via fill)
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p95"], name="p95", line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p75"], name="p75", fill='tonexty', line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p50"], name="Median", fill='tonexty'))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p25"], name="p25", fill='tonexty', line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p10"], name="p10", fill='tonexty', line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p5"], name="p5", line=dict(width=0)))

    # Deterministic path overlay
    fig.add_trace(go.Scatter(x=deterministic["age"], y=deterministic["balance"], name="Deterministic", line=dict(width=2)))

    fig.update_layout(
        xaxis_title="Age",
        yaxis_title="Portfolio Balance ($)",
        hovermode="x unified",
        legend_title="Percentiles",
        height=520,
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Failure Probability by Age")
    fail_fig = go.Figure()
    fail_fig.add_trace(go.Bar(x=pct_df["age"], y=(pct_df["failure_prob"] * 100.0)))
    fail_fig.update_layout(
        xaxis_title="Age",
        yaxis_title="% of paths with $0 balance",
        height=520,
    )
    st.plotly_chart(fail_fig, use_container_width=True)

# Table & download
st.subheader("Deterministic Projection Table")
st.dataframe(deterministic.style.format({"income": "${:,.0f}", "spend": "${:,.0f}", "balance": "${:,.0f}"}), use_container_width=True)

csv = sample_df.to_csv(index=False).encode("utf-8")
st.download_button("Download a sample simulation (CSV)", data=csv, file_name="sample_simulation.csv", mime="text/csv")

# Notes and disclaimers
st.caption(
    "This tool is for educational purposes only and does not constitute financial advice. "
    "Returns are modeled as independent normal draws; actual markets exhibit fat tails and serial dependence. "
    "Consider layering in fees, taxes, and asset allocation for realism.")

