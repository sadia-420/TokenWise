"""How to connect your own AI code. This one fakes the API call, so it is free."""
from tracker import BudgetExceeded, check_limit, log_usage

try:
    check_limit("Shop")
    # Replace these two numbers with the token counts from your real API response
    input_tokens, output_tokens = 1200, 300
    cost = log_usage("Shop", "chatbot", "model-small", input_tokens, output_tokens)
    print(f"Saved. This request cost ${cost:.6f}")
except BudgetExceeded as error:
    print("Blocked:", error)
