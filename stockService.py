import os
import requests
import logging
import time
from dotenv import load_dotenv
from data_fetch import normalize_symbol, is_us_stock, US_TICKERS

load_dotenv('.env')

logger = logging.getLogger(__name__)

# Simple in-memory cache
_price_cache = {}
_cache_ttl = 60  # Cache for 60 seconds

def get_cached_price(symbol):
    """Get cached price if available and not expired."""
    if symbol in _price_cache:
        price, timestamp = _price_cache[symbol]
        if time.time() - timestamp < _cache_ttl:
            return price
    return None

def set_cached_price(symbol, price):
    """Cache a price with timestamp."""
    _price_cache[symbol] = (price, time.time())
    logger.info(f"Cached price for {symbol}: {price}")

# Read API keys AFTER load_dotenv
def get_api_keys():
    return os.environ.get('STOCK_API_KEY', ''), os.environ.get('FINNHUB_KEY', '')

API_KEY, FINNHUB_KEY = get_api_keys()
logger.info(f"Loaded API keys: STOCK_API_KEY={'set' if API_KEY else 'not set'}, FINNHUB_KEY={'set' if FINNHUB_KEY else 'not set'}")

TWELVE_DATA_URL = "https://api.twelvedata.com/price"
FINNHUB_URL = "https://finnhub.io/api/v1/quote"

def clean_symbol(symbol):
    """Remove .NS or .BO suffixes for API calls."""
    if symbol:
        return symbol.replace('.NS', '').replace('.BO', '').strip()
    return symbol

def get_yahoo_price_fallback(symbol):
    """Get price from Yahoo Finance as fallback."""
    try:
        import requests
        # Ensure NS suffix for Indian stocks
        clean_sym = clean_symbol(symbol)
        if not clean_sym.endswith('.NS') and not clean_sym.endswith('.BO'):
            clean_sym = f"{clean_sym}.NS"
        
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{clean_sym}?range=1d&interval=1d"
        r = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        if r.status_code == 200:
            data = r.json()
            result = data.get('chart', {}).get('result', [])
            if result:
                price = result[0].get('meta', {}).get('regularMarketPrice')
                if price:
                    logger.info(f"Yahoo price for {symbol}: {price}")
                    set_cached_price(clean_symbol(symbol), price)
                    return {
                        'success': True,
                        'price': float(price),
                        'source': 'yahoo'
                    }
    except Exception as e:
        logger.warning(f"Yahoo fallback error: {e}")
    return None

def get_stock_price(symbol):
    """
    Fetches stock price using Twelve Data API with Finnhub & Yahoo fallbacks.
    Uses in-memory cache to avoid rate limits.
    Returns dict with success, price, source fields.
    """
    _, api_sym = normalize_symbol(symbol)
    clean_sym = api_sym.replace('.NS', '').replace('.BO', '')
    
    # Check cache first
    cached = get_cached_price(clean_sym)
    if cached is not None:
        logger.info(f"Using cached price for {symbol}: {cached}")
        return {
            'success': True,
            'price': cached,
            'source': 'cache'
        }
    
    if not API_KEY:
        logger.warning("STOCK_API_KEY not configured, using fallback")
        return fallback_stock(clean_sym)
    
    is_indian = api_sym.endswith('.NS') or api_sym.endswith('.BO')
    
    try:
        response = requests.get(
            TWELVE_DATA_URL,
            params={
                "symbol": clean_sym,
                "exchange": "NSE" if is_indian else "NYSE",
                "apikey": API_KEY
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Twelve Data response for {symbol}: {data}")
            if data.get('price'):
                price = float(data['price'])
                logger.info(f"Twelve Data price for {symbol}: {price}")
                # Cache successful response
                set_cached_price(clean_sym, price)
                return {
                    'success': True,
                    'price': price,
                    'source': 'twelvedata'
                }
            # Check for error in response
            if data.get('code') or data.get('message'):
                logger.warning(f"Twelve Data error for {symbol}: {data}")
        
        logger.warning(f"Twelve Data failed for {symbol}, status: {response.status_code}, body: {response.text[:200] if response.text else 'empty'}")
        
    except requests.RequestException as e:
        logger.warning(f"Twelve Data request error for {symbol}: {e}")
    
    return fallback_stock(clean_sym)

def fallback_stock(symbol):
    """Finnhub fallback API."""
    if not FINNHUB_KEY:
        logger.warning("FINNHUB_KEY not configured")
        return {
            'success': False,
            'message': 'All APIs failed - no API keys configured'
        }
    
    _, api_sym = normalize_symbol(symbol)
    clean_sym = api_sym.replace('.NS', '').replace('.BO', '')
    is_indian = api_sym.endswith('.NS') or api_sym.endswith('.BO')
    
    # Finnhub expects NSE:SYMBOL for Indian, just SYMBOL for US
    finnhub_sym = f"NSE:{clean_sym}" if is_indian else clean_sym
    
    try:
        response = requests.get(
            FINNHUB_URL,
            params={
                "symbol": finnhub_sym,
                "token": FINNHUB_KEY
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Finnhub response for {symbol}: {data}")
            if data.get('c'):
                price = float(data['c'])
                logger.info(f"Finnhub price for {symbol}: {price}")
                set_cached_price(clean_sym, price)
                return {
                    'success': True,
                    'price': price,
                    'source': 'finnhub'
                }
        
    except Exception as e:
        logger.warning(f"Finnhub request error for {symbol}: {e}")
    
    logger.info(f"Trying Yahoo Finance for {symbol}")
    try:
        import urllib.request
        import json
        _, api_sym = normalize_symbol(symbol)
        
        variations = []
        if is_us_stock(clean_sym):
            variations = [clean_sym.upper()]
        else:
            variations = [
                f"{clean_sym}.NS",
                f"{clean_sym}.BO",
                clean_sym.upper()
            ]
        
        for variant in variations:
            try:
                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{variant}?range=1d&interval=1d"
                logger.info(f"Trying Yahoo URL: {url}")
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=10) as response:
                    data = json.loads(response.read().decode())
                    result = data.get('chart', {}).get('result', [])
                    if result:
                        price = result[0].get('meta', {}).get('regularMarketPrice')
                        if price:
                            logger.info(f"Yahoo price for {symbol} ({variant}): {price}")
                            set_cached_price(clean_sym, price)
                            return {
                                'success': True,
                                'price': float(price),
                                'source': 'yahoo'
                            }
            except Exception as inner:
                logger.warning(f"Yahoo variant {variant} failed: {inner}")
                continue
                
    except Exception as e:
        logger.warning(f"Yahoo fallback error: {e}")
    
    return {
        'success': False,
        'message': 'All stock APIs failed'
    }

def fetch_stock_price(symbol):
    """Simple function to get price for a symbol."""
    result = get_stock_price(symbol)
    if result['success']:
        return result['price']
    return None