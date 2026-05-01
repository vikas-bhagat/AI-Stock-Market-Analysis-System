from data_fetch import get_stock_price_api, get_historical_data

stocks = ['RELIANCE', 'TCS', 'WIPRO', 'INFY', 'HDFCBANK', 'SBIN', 'ITC']

print("=== Live Stock Prices ===")
for s in stocks:
    result = get_stock_price_api(s)
    print(f"{s}: Rs{result['price']} ({result['source']})")

print("\n=== Historical Data Test ===")
df = get_historical_data('RELIANCE', period='1mo')
print(f"RELIANCE: {len(df)} days of data")
print(df.tail(3))