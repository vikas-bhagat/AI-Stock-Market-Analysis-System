from data_fetch import resolve_symbol, fetch_stock_data

symbols = ['IOC', 'RELIANCE', 'TCS', 'AAPL', 'MSFT', 'GOOGL', 'INFY', 'HDFCBANK']

for s in symbols:
    resolved, _ = resolve_symbol(s)
    df = fetch_stock_data(resolved, period='1mo') if resolved else None
    print(f"{s} -> {resolved} -> {len(df) if df is not None else 'None'} rows")