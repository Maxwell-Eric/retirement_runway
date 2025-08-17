import pandas as pd
import streamlit as st
from retirement_runway.projections import IncomeStream

def sidebar_inputs(current_age_default: int = 49):
    with st.sidebar:
        st.header("Assumptions & Inputs")
        colA, colB = st.columns(2)

        with colA:
            current_age = st.number_input("Current age", min_value=18, max_value=100, value=current_age_default)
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
        default_income = pd.DataFrame([{"name": "Social Security", "annual_amount": 24000, "start_age": max(62, int(current_age)), "end_age": 110}])
        income_df = st.data_editor(default_income, num_rows="dynamic", use_container_width=True)

        st.markdown("---")
        st.subheader("Retirement Accounts")
        default_accounts = pd.DataFrame([{"name": "401k", "balance": 100000, "annual_contribution": 19500, "start_age": int(current_age), "end_age": 65, "annual_return": 0.06}])
        accounts_df = st.data_editor(default_accounts, num_rows="dynamic", use_container_width=True)

    # Convert DataFrame editors into proper lists
    streams = [
        IncomeStream(
            name=str(r.name),
            annual_amount=float(r.annual_amount),
            start_age=int(r.start_age),
            end_age=int(r.end_age),
        )
        for r in income_df.itertuples(index=False)
    ]

    # Convert accounts_df to simple list of dicts (always iterable)
    retirement_accounts_input = accounts_df.to_dict(orient="records")

    return (
        int(current_age),
        float(start_balance),
        float(annual_spend),
        float(exp_return),
        float(volatility),
        float(inflation),
        str(withdraw_timing),
        (int(horizon_years) if horizon_years else None),
        (int(retire_to_age) if retire_to_age else None),
        streams,
        int(st.number_input("Monte Carlo paths", 200, 5000, 2000, step=100)),
        int(st.number_input("Random seed (optional)", min_value=0, max_value=10_000_000, value=42)),
        retirement_accounts_input,
    )
