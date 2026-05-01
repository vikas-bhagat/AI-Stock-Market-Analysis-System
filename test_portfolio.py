from db_manager import DBManager
from data_fetch import fetch_latest_price
from profit_loss import calculate_unrealized_pnl

db = DBManager('database.db')
holdings = db.get_portfolio_as_dataframe(1).to_dict('records')

print("=== HOLDINGS & LIVE PRICES ===")
current_prices = {}

for h in holdings:
    symbol = h['symbol']
    buy_price = h['average_price']
    clean = symbol.replace('.NS', '').replace('.BO', '')
    
    live_price = fetch_latest_price(clean)
    current_prices[symbol] = live_price if live_price else buy_price
    
    print(f"{symbol}: Buy={buy_price}, Live={live_price}")

print("\n=== P&L with REAL prices ===")
pnl = calculate_unrealized_pnl(holdings, current_prices)

for h in pnl['holdings']:
    pnl_val = f"+{h['pnl']}" if h['pnl'] >= 0 else h['pnl']
    pnl_pct = f"+{h['pnl_pct']}%" if h['pnl_pct'] >= 0 else f"{h['pnl_pct']}%"
    print(f"{h['symbol']}: {pnl_val} ({pnl_pct})")

print(f"\nTotal P&L: Rs{pnl['summary']['total_pnl']} ({pnl['summary']['total_pnl_pct']}%)")