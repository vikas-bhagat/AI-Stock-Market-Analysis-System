from ai_brain_routes import analyze_stock_ai
import json

stocks = ['TCS', 'INFY', 'WIPRO', 'RELIANCE', 'SBIN', 'HDFCBANK']

print("=== AI BRAIN REAL ML ANALYSIS ===")
for s in stocks:
    result = analyze_stock_ai(s, investment_amount=10000)
    if 'error' in result:
        print(f"\n{s}: ERROR - {result['error']}")
    else:
        print(f"""
{s}:
  Current Price: Rs{result['current_price']}
  Predicted (ML): Rs{result['predicted_price']}
  Expected Return: {result['expected_return_percent']}%
  Signal: {result['signal']}
  Trend: {result['trend']}
  Risk: {result['risk']}
  Sentiment: {result['sentiment']}
  Buy Probability: {result['buy_probability']}%
  Reason: {result['reason']}
""")