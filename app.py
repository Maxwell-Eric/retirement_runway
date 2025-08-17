# app.py — Retirement Runway (Streamlit entry point)

from pathlib import Path

import pandas as pd
import streamlit as st

from retirement_runway.ui import sidebar_inputs
from retirement_runway.projections import deterministic_path, monte_carlo
from retirement_runway.utils import years_range, income_by_year
from retirement_runway.charts import render_balance_chart, render_failure_chart


def _find_asset(filename: str) -> Path | None:
    """Return a Path to an existing asset or None."""
    here = Path(__file__).parent
    candidates = [
        here / "retirement_runway" / "assets" / filename,
        here / "assets" / filename,
        here / filename,
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def main():
    st.set_page_config(page_title="Retirement Runway Planner", layout="wide")

    # Title + optional image banner
    col_logo, col_title = st.columns([1, 5], gap="large")
    with col_logo:
        umb = _find_asset("umbrella.png")
        if umb is not None:
            st.image(str(umb), use_container_width=True)
    with col_title:
        st.title("🏖️ Retirement Runway — Interactive Monte Carlo Planner")
        st.markdown("💰 Plan your retirement and see how long your money lasts!")

    # -------- Sidebar inputs (identical to monolith) --------
    (
        current_age,
        start_balance,
        annual_spend,
        exp_return,
        volatility,
        inflation,
        withdraw_timing,
        horizon_years,
        retire_to_age,
        streams,
        n_sims,
        seed,
    ) = sidebar_inputs()

    # -------- Build ages and income schedule --------
    ages, _ = years_range(current_age, horizon_years, retire_to_age)
    inc_sched = income_by_year(ages, streams)

    # -------- Deterministic projection --------
    with st.spinner("Calculating projections..."):
        deterministic_df = deterministic_path(
            start_balance=start_balance,
            annual_spend=annual_spend,
            real_return=exp_return,
            inflation=inflation,
            ages=ages,
            income_schedule=inc_sched,
            withdraw_start_of_year=(withdraw_timing == "Start of year"),
        )

    # -------- Monte Carlo simulation --------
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

    # -------- Charts: side by side --------
    left, right = st.columns([2, 1], gap="large")

    with left:
        st.subheader("Portfolio Balance Over Time — Monte Carlo Bands")
        render_balance_chart(pct_df, deterministic_df)

    with right:
        st.subheader("Failure Probability by Age")
        render_failure_chart(pct_df)

    # -------- Table & CSV download (non-intrusive) --------
    with st.expander("Deterministic Projection Table", expanded=False):
        st.dataframe(
            deterministic_df.style.format(
                {"income": "${:,.0f}", "spend": "${:,.0f}", "balance": "${:,.0f}"}
            ),
            use_container_width=True,
        )

    csv = sample_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download a sample simulation (CSV)",
        data=csv,
        file_name="sample_simulation.csv",
        mime="text/csv",
    )

    st.caption(
        "This tool is for educational purposes only and does not constitute financial advice. "
        "Returns are modeled as independent normal draws; actual markets exhibit fat tails and serial dependence. "
        "Consider layering in fees, taxes, and asset allocation for realism."
    )


if __name__ == "__main__":
    main()
