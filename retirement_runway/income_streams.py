# def social_security_stream(start_age, retirement_age, yearly_amount, total_years):
#     """Returns a list of extra income per year."""
#     stream = [0] * total_years
#     for i in range(total_years):
#         if i + start_age >= retirement_age:
#             stream[i] = yearly_amount
#     return stream
