from data_fetch import fetch_stock_data
import random

def get_symbol(sym):
    if sym in ['RELIANCE', 'TCS', 'WIPRO', 'INFY', 'HDFCBANK', 'TATAMOTORS']:
        return sym + '.NS'
    if '.' not in sym:
        return sym + '.NS'
    return sym

def build_sim_data(start_px, count=100):
    pts = [start_px]
    for _ in range(count - 1):
        pts.append(round(pts[-1] * (1 + random.uniform(-0.005, 0.005)), 2))
    return pts

for symbol in ['RELIANCE', 'TCS']:
    sym = get_symbol(symbol)
    print(f"\n=== {symbol} ({sym}) ===")
    
    # Try different periods
    for period in ['5d', '1mo']:
        data = fetch_stock_data(sym, period=period, interval='1d')
        print(f"Period {period}: {len(data) if data is not None else 'None'} rows")
        if data is not None and not data.empty:
            prices = data['Close'].dropna().tolist() if 'Close' in data.columns else data['close'].dropna().tolist()
            print(f"  Prices: {len(prices)}")
            print(f"  First: {prices[:3] if prices else 'empty'}")
            print(f"  Last: {prices[-3:] if prices else 'empty'}")