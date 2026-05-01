from db_manager import DBManager
from data_fetch import fetch_latest_price, resolve_symbol
from profit_loss import calculate_unrealized_pnl
import sqlite3

db = DBManager('database.db')

# Get holdings
holdings = db.get_portfolio_as_dataframe(1).to_dict('records')

print("=== Testing Live P&L ===")
current_prices = {}
for h in holdings:
    sym = h['symbol']
    raw_sym = sym.replace('.NS', '').replace('.BO', '')
    
    price = fetch_latest_price(raw_sym)
    if not price:
        price = fetch_latest_price(sym)
    
    print(f"{sym} (raw: {raw_sym}): buy={h['average_price']}, live_fetched={price}")
    current_prices[sym] = price if price else h['average_price']

# Calculate P&L
pnl = calculate_unrealized_pnl(holdings, current_prices)
print(f"\nP&L Results: {pnl}")