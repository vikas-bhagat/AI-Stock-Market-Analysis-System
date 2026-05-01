from ai_brain_routes import analyze_stock_ai

stocks = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'SBIN', 'ITC', 'BAJFINANCE', 'MARUTI', 'TITAN', 'ADANI']

for s in stocks:
    try:
        result = analyze_stock_ai(s)
        print(f"{s}: {result.get('signal', 'ERROR')} | Return:{result.get('expected_return', 'N/A')}% | Risk:{result.get('risk', 'N/A')} | Trend:{result.get('trend', 'N/A')}")
    except Exception as e:
        print(f"{s}: ERROR - {e}")