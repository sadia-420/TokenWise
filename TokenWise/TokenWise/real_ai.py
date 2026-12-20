from groq import Groq

from tracker import BudgetExceeded, check_limit, log_usage, set_price

MODEL = "openai/gpt-oss-20b"
# Paid price in USD per 1 million tokens (input, output), checked December 2026
set_price(MODEL, 0.075, 0.30)

client = Groq(api_key=input("Paste your Groq API key: ").strip())

while True:
    question = input("\nAsk something (or type exit): ").strip()
    if question.lower() == "exit":
        break
    if not question:
        continue
    try:
        check_limit("Shop")  # stops here if the budget is finished
    except BudgetExceeded as error:
        print("Blocked:", error)
        break
    response = client.chat.completions.create(
        model=MODEL, messages=[{"role": "user", "content": question}])
    usage = response.usage
    cost = log_usage("Shop", "chatbot", MODEL,
                     usage.prompt_tokens, usage.completion_tokens)
    print("\nAI:", response.choices[0].message.content)
    print(f"Tokens: {usage.prompt_tokens} in, {usage.completion_tokens} out. "
          f"Estimated cost: ${cost:.6f}")