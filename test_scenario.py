from ai_brain_routes import analyze_stock_ai

scenarios = ["Normal Market Conditions", "Tech & AI Boom", "Economic Recession", "Severe Market Crash"]

symbol = "TCS"

print(f"=== AI BRAIN WITH SCENARIOS ({symbol}) ===\n")

for scenario in scenarios:
    result = analyze_stock_ai(symbol, investment_amount=10000, scenario=scenario)
    if 'error' in result:
        print(f"ERROR: {result['error']}")
    else:
        print(f"""
Scenario: {scenario}
  Current: Rs{result['current_price']}
  Predicted: Rs{result['predicted_price']}
  Return: {result['expected_return_percent']}%
  BUY Probability: {result['buy_probability']}%
  SELL Probability: {result['sell_probability']}%
  Signal: {result['signal']}
""")