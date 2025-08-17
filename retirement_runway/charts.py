import plotly.graph_objects as go
import streamlit as st
import pandas as pd


def render_balance_chart(pct_df: pd.DataFrame, deterministic_df: pd.DataFrame):
    """Monte Carlo percentile bands with deterministic overlay."""
    fig = go.Figure()
    # Percentile bands
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p95"], name="p95", line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p75"], name="p75", fill='tonexty', line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p50"], name="Median", fill='tonexty'))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p25"], name="p25", fill='tonexty', line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p10"], name="p10", fill='tonexty', line=dict(width=0)))
    fig.add_trace(go.Scatter(x=pct_df["age"], y=pct_df["p5"], name="p5", line=dict(width=0)))

    # Deterministic overlay
    fig.add_trace(go.Scatter(x=deterministic_df["age"], y=deterministic_df["balance"], name="Deterministic", line=dict(width=2)))

    fig.update_layout(
        xaxis_title="Age",
        yaxis_title="Portfolio Balance ($)",
        hovermode="x unified",
        legend_title="Percentiles",
        height=520,
    )

    st.plotly_chart(fig, use_container_width=True)


def render_failure_chart(pct_df: pd.DataFrame):
    """Probability of running out of money by age."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=pct_df["age"], y=(pct_df["failure_prob"] * 100.0)))
    fig.update_layout(
        xaxis_title="Age",
        yaxis_title="% of paths with $0 balance",
        height=520,
    )
    st.plotly_chart(fig, use_container_width=True)
