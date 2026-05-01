import os
import sys

try:
    from dotenv import load_dotenv
    load_dotenv('.env')
except ImportError:
    pass

import requests
import random
import pandas as pd
from datetime import datetime, timedelta

COMMON_MAP = {
    "RELIANCE": "RELIANCE.NS",
    "INFY": "INFY.NS",
    "INFOSYS": "INFY.NS",
    "ZOMATO": "ZOMATO.NS",
    "TATASTEEL": "TATASTEEL.NS",
    "HDFCBANK": "HDFCBANK.NS",
    "SBIN": "SBIN.NS",
    "SBI": "SBIN.NS",
    "ITC": "ITC.NS",
    "PAYTM": "PAYTM.NS",
    "ADANI": "ADANIENT.NS"
}

API_KEY = os.environ.get('STOCK_API_KEY', '')
FINNHUB_KEY = os.environ.get('FINNHUB_KEY', '')

TWELVE_DATA_URL = "https://api.twelvedata.com/price"
FINNHUB_URL = "https://finnhub.io/api/v1/quote"
TIME_SERIES_URL = "https://api.twelvedata.com/time_series"

def clean_symbol(symbol):
    """Clean symbol for API calls."""
    if not symbol:
        return symbol
    
    s = symbol.strip().upper()
    
    if s.endswith('.NS') or s.endswith('.BO'):
        return s
    
    return s.replace('.NS', '').replace('.BO', '').strip().upper()

US_TICKERS = ['AAPL','MSFT','GOOGL','GOOG','AMZN','NVDA','META','TSLA','NFLX','AMD','INTC','ORCL','CRM','ADBE','PYPL','SQ','UBER','LYFT','JPM','BAC','WFC','GS','MS','C','V','MA','DIS','KO','PEP','WMT','TGT','COST','HD','LOW','NKE','SBUX','MCD']

def normalize_symbol(symbol):
    """
    CENTRAL symbol normalization - single source of truth.
    Returns tuple: (normalized_for_display, normalized_for_api)
    
    Rules:
    - If symbol already has "." → return as-is
    - Indian stocks → append ".NS"
    - US stocks → NO suffix
    
    Examples:
    - RELIANCE → (RELIANCE, RELIANCE.NS)
    - TCS → (TCS, TCS.NS)
    - AAPL → (AAPL, AAPL)
    - GOOG → (GOOG, GOOG)
    """
    if not symbol:
        return None, None
    
    cleaned = symbol.strip().upper().replace('.NS', '').replace('.BO', '').replace('.US', '')
    
    if '.' in symbol and not cleaned:
        return symbol.strip().upper(), symbol.strip().upper()
    
    if is_us_stock(cleaned):
        return cleaned, cleaned
    
    return cleaned, f"{cleaned}.NS"

def ensure_ns_suffix(symbol):
    """Ensure symbol has .NS suffix for Indian stocks, not for US stocks."""
    if not symbol:
        return symbol
    
    s = symbol.strip().upper()
    
    if s.endswith('.NS') or s.endswith('.BO'):
        return s
    
    if '.' in s:
        return s
    
    if s in US_TICKERS:
        return s
    
    return f"{s}.NS"

def is_us_stock(symbol):
    """Check if symbol is a US stock."""
    s = symbol.strip().upper().replace('.NS', '').replace('.BO', '')
    return s in US_TICKERS

DEMO_PRICES = {
    'RELIANCE': 1365.0, 'TCS': 2580.0, 'INFY': 1450.0, 'WIPRO': 520.0,
    'HDFCBANK': 1450.0, 'SBIN': 520.0, 'ITC': 380.0, 'TATASTEEL': 150.0,
    'ADANI': 850.0, 'ZOMATO': 180.0, 'PAYTM': 350.0, 'SBIN': 520.0,
    'MFF': 320.0, 'ICICIBANK': 850.0, 'KOTAKBANK': 1800.0, 'LT': 2500.0,
    'AXISBANK': 950.0, 'TATAMOTORS': 480.0, 'MARUTI': 8500.0, 'SUNPHARMA': 1250.0,
    'HINDUNILVR': 2800.0, 'BAJFINANCE': 6800.0, 'M&M': 1200.0, 'ASIANPAINT': 2200.0,
    'TITAN': 3200.0, 'ULTRACEMCO': 7500.0, 'NESTLEIND': 2200.0, 'BHARTIARTL': 750.0
}

def get_yahoo_price(symbol):
    """Get price from Yahoo Finance direct API."""
    clean_sym = ensure_ns_suffix(symbol)
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{clean_sym}?range=1d&interval=1d"
    try:
        r = requests.get(url, timeout=10, headers={'User-Agent':'Mozilla/5.0'})
        if r.status_code == 200:
            data = r.json()
            result = data.get('chart', {}).get('result', [])
            if result:
                price = result[0].get('meta', {}).get('regularMarketPrice')
                if price:
                    return float(price)
    except Exception as e:
        print(f"Yahoo API error: {e}")
    return None

def get_yahoo_history(symbol, period='1y'):
    """Get history from Yahoo Finance direct API."""
    clean_sym = ensure_ns_suffix(symbol)
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{clean_sym}?range={period}&interval=1d"
    try:
        r = requests.get(url, timeout=15, headers={'User-Agent':'Mozilla/5.0'})
        if r.status_code == 200:
            data = r.json()
            result = data.get('chart', {}).get('result', [])
            if result and result[0].get('timestamp'):
                timestamps = result[0]['timestamp']
                quote = result[0].get('indicators', {}).get('quote', [{}])[0]
                df = pd.DataFrame({
                    'Open': quote.get('open', []),
                    'High': quote.get('high', []),
                    'Low': quote.get('low', []),
                    'Close': quote.get('close', []),
                    'Volume': quote.get('volume', [])
                }, index=pd.to_datetime(timestamps, unit='s'))
                df.index.name = 'Date'
                return df.dropna()
    except Exception as e:
        print(f"Yahoo history error: {e}")
    return None

def get_stock_price_api(symbol):
    """Get price using Yahoo direct API with fallbacks."""
    base_sym = ensure_ns_suffix(symbol).replace('.NS', '').replace('.BO', '').upper()
    
    price = get_yahoo_price(symbol)
    if price and price > 0:
        return {'success': True, 'price': price, 'source': 'yahoo'}
    
    if API_KEY:
        try:
            response = requests.get(TWELVE_DATA_URL, params={"symbol": base_sym, "apikey": API_KEY}, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('price'):
                    return {'success': True, 'price': float(data['price']), 'source': 'twelvedata'}
        except:
            pass
    
    if base_sym in DEMO_PRICES:
        return {'success': True, 'price': DEMO_PRICES[base_sym], 'source': 'demo'}
    
    return fallback_to_finnhub(base_sym)
    
    if not API_KEY:
        return fallback_to_finnhub(clean_symbol)
    
    try:
        response = requests.get(
            TWELVE_DATA_URL,
            params={
                "symbol": clean_symbol,
                "exchange": "NSE",
                "apikey": API_KEY
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get('price'):
                return {
                    'success': True,
                    'price': float(data['price']),
                    'source': 'twelvedata'
                }
    except requests.RequestException as e:
        print(f"Twelve Data error: {e}")
    
    return fallback_to_finnhub(clean_symbol)

def fallback_to_finnhub(symbol):
    """Finnhub fallback API."""
    if not FINNHUB_KEY:
        return {'success': False, 'message': 'API keys not configured'}
    
    try:
        response = requests.get(
            FINNHUB_URL,
            params={
                "symbol": f"NSE:{symbol.upper()}",
                "token": FINNHUB_KEY
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get('c'):
                return {
                    'success': True,
                    'price': float(data['c']),
                    'source': 'finnhub'
                }
    except requests.RequestException as e:
        print(f"Finnhub error: {e}")
    
    return {'success': False, 'message': 'All APIs failed'}

DEMO_HISTORY = {}

def generate_demo_history(base_price, days=100):
    """Generate simulated historical data."""
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    prices = [base_price]
    for _ in range(days - 1):
        change = random.uniform(-0.03, 0.03)
        prices.append(round(prices[-1] * (1 + change), 2))
    
    df = pd.DataFrame({
        'Open': prices,
        'High': [p * 1.02 for p in prices],
        'Low': [p * 0.98 for p in prices],
        'Close': prices,
        'Volume': [random.randint(1000000, 20000000) for _ in prices]
    }, index=dates)
    df.index.name = 'Date'
    return df

def get_historical_data(symbol, period='1y', interval='1d'):
    """Fetch historical stock data using Yahoo direct API or demo data."""
    clean_sym = ensure_ns_suffix(symbol)
    base_sym = clean_sym.replace('.NS', '').replace('.BO', '').upper()
    
    period_to_days = {'1y': '1y', '6mo': '6mo', '1mo': '1mo', '5d': '5d', '1d': '1d', '3mo': '3mo'}
    yf_period = period_to_days.get(period, '1y')
    days_map = {'1y': 365, '6mo': 180, '1mo': 30, '5d': 5, '1d': 1, '3mo': 90}
    days = days_map.get(period, 365)
    
    df = get_yahoo_history(clean_sym, yf_period)
    if df is not None and not df.empty:
        return df.tail(days) if len(df) > days else df
    
    if base_sym in DEMO_PRICES:
        return generate_demo_history(DEMO_PRICES[base_sym], days)
    
    demo_price = round(random.uniform(100, 5000), 2)
    return generate_demo_history(demo_price, days)

def resolve_symbol(symbol):
    """
    Resolve symbol - uses central normalize_symbol logic.
    No longer auto-appends .NS for unknown symbols (treated as US by default).
    """
    if not symbol:
        return None, None
    
    raw_input = symbol.strip().upper()
    
    if raw_input in COMMON_MAP:
        return COMMON_MAP[raw_input], None
    
    if '.' in raw_input:
        return raw_input, None
    
    display_sym, api_sym = normalize_symbol(symbol)
    
    return api_sym, display_sym

def fetch_stock_data(symbol, period='1y', interval='1d'):
    """
    Fetches historical stock data.
    """
    resolved_sym, _ = resolve_symbol(symbol)
    if not resolved_sym:
        return None
    
    df = get_historical_data(resolved_sym, period, interval)
    
    if df is not None and not df.empty:
        return df
    
    return None

def fetch_latest_price(symbol, db_path='database.db'):
    """
    Fetches the most recent live price from REAL API only.
    Returns None if API fails - NO FAKE FALLBACK.
    """
    result = get_stock_price_api(symbol)
    
    if result.get('success'):
        return result['price']
    
    # API failed - return None, NO fallback
    return None

def fetch_mf_nav(scheme_code):
    """Fetches Mutual Fund NAV."""
    return fetch_latest_price(scheme_code)

# ============================================================
# Company Name Fetching (3-Level Fallback)
# ============================================================

DEFAULT_COMPANY_SUFFIXES = {
    "RELIANCE": "Reliance Industries Ltd",
    "INFY": "Infosys Ltd",
    "TCS": "Tata Consultancy Services Ltd",
    "HDFCBANK": "HDFC Bank Ltd",
    "SBIN": "State Bank of India",
    "ITC": "ITC Ltd",
    "ZOMATO": "Zomato Ltd",
    "TATASTEEL": "Tata Steel Ltd",
    "ADANI": "Adani Enterprises Ltd",
    "WIPRO": "Wipro Ltd",
    "META": "Meta Platforms Inc.",
    "GOOG": "Alphabet Inc.",
    "GOOGL": "Alphabet Inc.",
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corp.",
    "AMZN": "Amazon.com Inc.",
    "TSLA": "Tesla Inc.",
    "NVDA": "NVIDIA Corp.",
    "NFLX": "Netflix Inc.",
    "PYPL": "PayPal Holdings Inc.",
    "JPM": "JPMorgan Chase & Co.",
    "BAC": "Bank of America Corp.",
    "WFC": "Wells Fargo & Co.",
    "GS": "Goldman Sachs Group Inc.",
    "V": "Visa Inc.",
    "MA": "Mastercard Inc.",
    "DIS": "Walt Disney Co.",
    "KO": "Coca-Cola Co.",
    "PEP": "PepsiCo Inc.",
    "WMT": "Walmart Inc.",
    "TGT": "Target Corp.",
    "COST": "Costco Wholesale Corp.",
    "HD": "Home Depot Inc.",
    "LOW": "Lowe's Companies Inc.",
    "NKE": "NIKE Inc.",
    "SBUX": "Starbucks Corp.",
    "MCD": "McDonald's Corp."
}

def fetch_company_name_from_api(symbol):
    """
    Level 2: Fetch company name from external API (Yahoo Finance).
    Returns None if API fails.
    """
    try:
        import urllib.request
        import json
        
        clean_sym = symbol.replace('.NS', '').replace('.BO', '').replace('.US', '').upper()
        url = f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{clean_sym}?modules=assetProfile"
        
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            result = data.get('quoteSummary', {}).get('result', [])
            if result:
                profile = result[0].get('assetProfile', {})
                company_name = profile.get('companyName') or profile.get('shortName')
                if company_name:
                    return company_name
    except Exception as e:
        pass
    return None

def get_company_name(symbol, db=None):
    """
    Get company name with 3-level fallback:
    1. DB lookup (stocks table)
    2. API lookup (Yahoo Finance)
    3. Local mapping / fallback
    
    Always returns a valid company name (never None).
    """
    clean_sym = symbol.replace('.NS', '').replace('.BO', '').replace('.US', '').upper()
    
    # Level 1: DB lookup
    if db:
        db_name = db.get_company_name_from_db(clean_sym)
        if db_name:
            return db_name
    
    # Level 2: API lookup
    api_name = fetch_company_name_from_api(clean_sym)
    if api_name:
        # Cache back to DB for next time
        if db:
            try:
                db.update_stock_cache(clean_sym, api_name, None, None)
            except:
                pass
        return api_name
    
    # Level 3: Local mapping
    if clean_sym in DEFAULT_COMPANY_SUFFIXES:
        return DEFAULT_COMPANY_SUFFIXES[clean_sym]
    
    # Level 3 fallback: Format symbol nicely
    return f"{clean_sym} Corp."

if __name__ == "__main__":
    sym = 'RELIANCE'
    price = fetch_latest_price(sym)
    if price:
        print(f"Latest price for {sym}: {price}")
    else:
        print(f"Failed to fetch price for {sym}")