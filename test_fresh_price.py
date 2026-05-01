from data_fetch import fetch_latest_price, get_yahoo_price
from profit_loss import calculate_unrealized_pnl
from db_manager import DBManager

db = DBManager('database.db')
holdings = db.get_portfolio_as_dataframe(1).to_dict('records')

print("=== FORCED FRESH PRICES ===")
current_prices = {}

for h in holdings:
    symbol = h['symbol']
    buy_price = float(h.get('average_price', 0))
    
    test_symbol = symbol.replace('.NS', '').replace('.BO', '')
    
    # Always get FRESH price 
    fresh_price = fetch_latest_price(test_symbol)
    
    print(f"\n{symbol}:")
    print(f"  Buy price in DB: {buy_price}")
    print(f"  Fresh from Yahoo: {fresh_price}")
    
    if fresh_price and fresh_price > 0:
        final_price = fresh_price
    else:
        final_price = buy_price
    
    current_prices[symbol] = final_price
    print(f"  FINAL PRICE used: {final_price}")

# Calculate P&L
pnl = calculate_unrealized_pnl(holdings, current_prices)
print(f"\n=== P&L RESULT ===")
for h in pnl['holdings']:
    print(f"{h['symbol']}: Buy {h['buy_price']} x {h['quantity']} = Current {h['current_price']} | P&L: {h['pnl']} ({h['pnl_pct']}%)")

print(f"\nTotal: {pnl['summary']}")