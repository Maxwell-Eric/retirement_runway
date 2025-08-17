# import numpy as np
# import pandas as pd
#
#
# def monte_carlo_projection(starting_savings, yearly_expenses, years, returns, volatility, inflation, extra_income=None,
#                            n_simulations=1000):
#     """Run Monte Carlo simulations and return a DataFrame of balances over time."""
#     results = np.zeros((n_simulations, years))
#
#     for i in range(n_simulations):
#         balance = starting_savings
#         sim = []
#         # for year in range(years):
#             rand_return = np.random.normal(returns, volatility)
#             balance = balance * (1 + rand_return)
#             balance = balance - yearly_expenses
#             if extra_income:
#                 balance += extra_income[year] if year < len(extra_income) else 0
#             balance = balance / (1 + inflation)
#             sim.append(balance)
#         results[i, :] = sim
#
#     df = pd.DataFrame(results, columns=[f'Year {y + 1}' for y in range(years)])
#     return df
