import requests
import time
import pandas as pd
from datetime import datetime

def get_price(symbol):
    """Get price from Yahoo Finance - handles both NSE and US stocks."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json'
    }
    
    # Try with .NS for Indian stocks
    for suffix in ['', '.NS', '.BO']:
        try:
            sym = symbol + suffix
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=1d"
            r = requests.get(url, headers=headers, timeout=5)
            if r.status_code == 200:
                data = r.json()
                result = data.get('chart', {}).get('result', [])
                if result:
                    price = result[0].get('meta', {}).get('regularMarketPrice')
                    if price:
                        return float(price), suffix
        except:
            pass
    return None, None

NSE_STOCKS = [
    'RELIANCE', 'TCS', 'INFY', 'WIPRO', 'HDFCBANK', 'SBIN', 'ITC', 'TATASTEEL',
    'ADANIENT', 'ICICIBANK', 'KOTAKBANK', 'LT', 'AXISBANK', 'TATAMOTORS', 'MARUTI', 
    'SUNPHARMA', 'HINDUNILVR', 'BAJFINANCE', 'M&M', 'ASIANPAINT', 'TITAN', 'ULTRACEMCO', 
    'NESTLEIND', 'BHARTIARTL', 'HCLTECH', 'TECHM', 'ONGC', 'COALINDIA', 'POWERGRID',
    'NTPC', 'BPCL', 'IOC', 'BANDHANBANK', 'GRASIM', 'CIPLA', 'DRREDDY', 'HEROMOTOCO'
]

US_STOCKS = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'NFLX', 'AMD',
    'INTC', 'ORCL', 'CRM', 'ADBE', 'PYPL', 'SQ', 'UBER', 'JPM', 'BAC',
    'WFC', 'GS', 'V', 'MA', 'DIS', 'KO', 'PEP', 'WMT', 'HD', 'LOW', 'NKE'
]

print("=" * 70)
print("NSE - National Stock Exchange India")
print("=" * 70)

nse_data = []
for s in NSE_STOCKS:
    price, suffix = get_price(s)
    if price:
        nse_data.append((s, price))
        print(f"{s}: Rs{price:.2f}")
    else:
        print(f"{s}: --")
    time.sleep(0.1)

print("\n" + "=" * 70)
print("NYSE NASDAQ - US Markets")
print("=" * 70)

us_data = []
for s in US_STOCKS:
    price, suffix = get_price(s)
    if price:
        us_data.append((s, price))
        print(f"{s}: ${price:.2f}")
    else:
        print(f"{s}: --")
    time.sleep(0.1)

print(f"\n=== SUMMARY ===")
print(f"NSE Stocks: {len(nse_data)}")
print(f"US Stocks: {len(us_data)}")
print(f"Total: {len(nse_data) + len(us_data)}")
print("=" * 70)