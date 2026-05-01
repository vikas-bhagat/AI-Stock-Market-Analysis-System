from ai_brain_routes import analyze_stock_ai

stocks = ['TCS', 'INFY', 'WIPRO', 'RELIANCE', 'SBIN']

print("=== AI BRAIN PREDICTION ===")
for s in stocks:
    result = analyze_stock_ai(s, investment_amount=10000)
    if 'error' in result:
        print(f"{s}: ERROR - {result['error']}")
    else:
        print(f"\n{s}:")
        print(f"  Current Price: Rs{result['current_price']}")
        print(f"  Predicted: Rs{result['predicted_price']}")
        print(f"  Return: {result['expected_return_percent']}%")
        print(f"  Profit/Loss: Rs{result['expected_profit_loss']}")
        print(f"  Signal: {result['signal']}")
        print(f"  Trend: {result['trend']}")