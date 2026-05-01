from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from simulator_db import sim_db
from data_fetch import fetch_latest_price, resolve_symbol, fetch_stock_data
import random

simulator_bp = Blueprint('simulator', __name__, template_folder='templates')

DEFAULT_STOCKS = ['RELIANCE', 'TCS', 'WIPRO', 'INFY', 'HDFCBANK', 'TATAMOTORS']

SIM_MAP = {
    'RELIANCE': 'RELIANCE.NS',
    'TCS': 'TCS.NS',
    'WIPRO': 'WIPRO.NS',
    'INFY': 'INFY.NS',
    'HDFCBANK': 'HDFCBANK.NS',
    'TATAMOTORS': 'TATAMOTORS.NS'
}

# Cache for prices and symbols tracked in the current session
session_stocks = set(DEFAULT_STOCKS)
price_cache = {}

def get_symbol(sym):
    if sym in SIM_MAP:
        return SIM_MAP[sym]
    if '.' not in sym:
        return f"{sym}.NS"
    return sym

@simulator_bp.route('/simulator')
@login_required
def simulator_index():
    wallet = sim_db.get_wallet(current_user.id)
    holdings = sim_db.get_holdings(current_user.id)
    positions = sim_db.get_positions(current_user.id)
    orders = sim_db.get_orders(current_user.id)
    
    # Initialize price cache for default stocks if empty
    if not price_cache:
        for sym in DEFAULT_STOCKS:
            price_cache[sym] = {'price': 0, 'change': 0}

    return render_template('simulator/index.html', 
                           wallet=wallet, 
                           holdings=holdings, 
                           positions=positions, 
                           orders=orders,
                           demo_stocks=list(session_stocks),
                           initial_prices=price_cache)

@simulator_bp.route('/api/sim/search', methods=['POST'])
@login_required
def search_stock():
    query = request.json.get('query', '').upper()
    if not query:
        return jsonify({'success': False, 'message': 'Empty search query'})
    
    sym, _ = resolve_symbol(query)
    if sym:
        display_sym = sym.split('.')[0] if ('.NS' in sym or '.BO' in sym) else sym
        
        SIM_MAP[display_sym] = sym
        session_stocks.add(display_sym)
        
        try:
            latest = fetch_latest_price(sym)
            if not latest or latest <= 0:
                latest = random.uniform(100.0, 5000.0)
            
            prev_price = price_cache.get(display_sym, {}).get('price', latest)
            if not prev_price or prev_price <= 0:
                prev_price = latest
            
            change = latest - prev_price
            change_pct = (change / prev_price * 100) if prev_price != 0 else 0.0
            
            price_cache[display_sym] = {
                'price': round(float(latest), 2),
                'change': round(float(change), 2),
                'change_pct': round(float(change_pct), 2)
            }
            
            return jsonify({
                'success': True,
                'symbol': display_sym,
                'data': price_cache[display_sym]
            })
        except Exception as e:
            return jsonify({'success': False, 'message': f'Error: {str(e)}'})
            
    return jsonify({'success': False, 'message': 'Stock not found'})

@simulator_bp.route('/api/sim/prices')
@login_required
def get_prices():
    updates = {}
    for sym in session_stocks:
        try:
            yf_sym = get_symbol(sym)
            price = fetch_latest_price(yf_sym)
            current_price = float(price) if price else price_cache.get(sym, {}).get('price', 0)
            
            if current_price <= 0:
                current_price = random.uniform(100.0, 1000.0)
            
            if current_price > 0:
                volatility = current_price * random.uniform(-0.001, 0.001)
                current_price = round(current_price + volatility, 2)
            
            prev_price = price_cache.get(sym, {}).get('price', 0)
            if prev_price <= 0:
                prev_price = current_price
            
            change = current_price - prev_price
            change_pct = (change / prev_price * 100) if prev_price != 0 else 0.0
            
            price_cache[sym] = {
                'price': round(float(current_price), 2),
                'change': round(float(change), 2),
                'change_pct': round(float(change_pct), 2)
            }
            
            total_change_pct = price_cache[sym].get('change_pct', 0)
            if total_change_pct > 1.5:
                insight = "Strong Buy"
                insight_color = "success"
            elif total_change_pct < -1.5:
                insight = "Watch"
                insight_color = "danger"
            else:
                insight = "Hold"
                insight_color = "warning"
                
            updates[sym] = price_cache[sym].copy()
            updates[sym].update({
                'insight': insight,
                'insight_color': insight_color
            })
        except Exception as e:
            print(f"Error processing {sym}: {e}")
            fallback_price = price_cache.get(sym, {}).get('price', 0)
            if fallback_price <= 0:
                fetched = fetch_latest_price(yf_sym)
                fallback_price = float(fetched) if fetched else random.uniform(100.0, 1000.0)
            
            fallback_change = price_cache.get(sym, {}).get('change', 0.0)
            fallback_change_pct = price_cache.get(sym, {}).get('change_pct', 0.0)
            
            updates[sym] = {
                'price': fallback_price, 
                'change': fallback_change, 
                'change_pct': fallback_change_pct,
                'insight': 'Hold', 
                'insight_color': 'warning'
            }
    
    return jsonify(updates)

@simulator_bp.route('/api/sim/order', methods=['POST'])
@login_required
def place_order():
    data = request.json
    symbol = data.get('symbol')
    action = data.get('action') # BUY / SELL
    order_type = data.get('order_type') # DELIVERY / INTRADAY
    qty = int(data.get('quantity', 0))
    
    # Ensure we use the latest cached price
    price_info = price_cache.get(symbol)
    if not price_info or qty <= 0:
        return jsonify({'success': False, 'message': 'Invalid Order details or price not available.'})
        
    price = price_info['price']
    success, msg = sim_db.execute_order(current_user.id, symbol, action, order_type, qty, price)
    return jsonify({'success': success, 'message': msg, 'price': price})

@simulator_bp.route('/api/sim/wallet', methods=['POST'])
@login_required
def manage_wallet():
    data = request.json
    amount = float(data.get('amount', 0))
    action = data.get('action', 'ADD')
    
    wallet = sim_db.get_wallet(current_user.id)
    
    if action == 'WITHDRAW':
        if wallet['balance'] < amount:
            return jsonify({'success': False, 'message': 'Insufficient virtual funds to withdraw.'})
        sim_db.update_wallet(current_user.id, -amount)
        return jsonify({'success': True, 'message': f'Withdrawal of Rs {amount} simulated.'})
    else:
        sim_db.update_wallet(current_user.id, amount)
        return jsonify({'success': True, 'message': f'Virtual wallet credited by Rs {amount}.'})

@simulator_bp.route('/api/sim/holdings')
@login_required
def get_holdings():
    holdings = sim_db.get_holdings(current_user.id)
    # Calculate live P&L
    enriched = []
    total_inv = 0
    total_val = 0
    for h in holdings:
        sym = h['symbol']
        qty = h['quantity']
        avg = h['average_price']
        live = price_cache.get(sym, {}).get('price', avg)
        if live == 0: live = avg
        
        inv = avg * qty
        val = live * qty
        pnl = val - inv
        pnl_pct = (pnl / inv * 100) if inv > 0 else 0
        
        total_inv += inv
        total_val += val
        
        enriched.append({
            'symbol': sym,
            'quantity': qty,
            'average_price': avg,
            'current_price': live,
            'market_value': round(val, 2),
            'pnl': round(pnl, 2),
            'pnl_pct': round(pnl_pct, 2)
        })
    
    overall_pnl = total_val - total_inv
    summary = {
        'total_investment': round(total_inv, 2),
        'current_value': round(total_val, 2),
        'total_pnl': round(overall_pnl, 2)
    }
        
    return jsonify({'holdings': enriched, 'summary': summary})

@simulator_bp.route('/api/sim/positions')
@login_required
def get_positions():
    positions = sim_db.get_positions(current_user.id)
    enriched = []
    for p in positions:
        sym = p['symbol']
        qty = p['quantity']
        entry = p['entry_price']
        live = price_cache.get(sym, {}).get('price', entry)
        if live == 0: live = entry
        
        pnl = (live - entry) * qty
        enriched.append({
            'symbol': sym,
            'quantity': qty,
            'entry_price': entry,
            'current_price': live,
            'pnl': round(pnl, 2)
        })
    return jsonify({'positions': enriched})

@simulator_bp.route('/api/sim/orders_history')
@login_required
def get_orders_history():
    orders = sim_db.get_orders(current_user.id)
    return jsonify({'orders': orders})

@simulator_bp.route('/api/sim/chart/<symbol>')
@login_required
def get_chart_data(symbol):
    tf = request.args.get('tf', '1D')
    sym = get_symbol(symbol)
    
    period_map = {
        '1D': '5d', '1W': '5d', '1M': '1mo', '1Y': '1y', '5Y': '5y', 'ALL': 'max'
    }
    period = period_map.get(tf, '5d')
    
    def build_sim_data(start_px, count=100):
        pts = [start_px]
        for _ in range(count - 1):
            pts.append(round(pts[-1] * (1 + random.uniform(-0.005, 0.005)), 2))
        return pts
    
    try:
        data = fetch_stock_data(sym, period=period, interval='1d')
        
        if data is None or data.empty or len(data) < 5:
            base_px = price_cache.get(symbol, {}).get('price', random.uniform(100, 1000))
            if base_px <= 0: base_px = random.uniform(100, 1000)
            prices = build_sim_data(base_px)
            return jsonify({'success': True, 'symbol': symbol, 'prices': prices})
        
        if 'close' in data.columns:
            prices = data['close'].dropna().tolist()
        elif 'Close' in data.columns:
            prices = data['Close'].dropna().tolist()
        else:
            base_px = price_cache.get(symbol, {}).get('price', 100.0)
            prices = build_sim_data(base_px)
        
        if not prices or len(prices) < 5:
            base_px = price_cache.get(symbol, {}).get('price', 100.0)
            prices = build_sim_data(base_px)
        
        prices = [float(p) for p in prices[:100]]
        
        return jsonify({
            'success': True,
            'symbol': symbol,
            'prices': prices
        })
    except Exception as e:
        print(f"Chart error: {e}")
        base_px = price_cache.get(symbol, {}).get('price', 100.0)
        if base_px <= 0: base_px = random.uniform(100, 1000)
        prices = build_sim_data(base_px)
        return jsonify({'success': True, 'symbol': symbol, 'prices': prices})
