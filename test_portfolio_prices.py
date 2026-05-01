from data_fetch import fetch_latest_price, resolve_symbol

# Test what price is fetched vs what user bought
test_symbols = ['IOC', 'M&M', 'RELIANCE', 'TCS']

print("=== Live Market Prices ===")
for s in test_symbols:
    resolved, _ = resolve_symbol(s)
    price = fetch_latest_price(resolved)
    print(f"{s} -> {resolved}: Rs{price if price else 'FAILED'}")

print("\n=== Current Holdings in DB ===")
from db_manager import DBManager
db = DBManager('database.db')
holdings = db.get_portfolio_as_dataframe(1).to_dict('records')
for h in holdings:
    print(f"{h['symbol']}: bought at Rs{h['average_price']}, qty={h['quantity']}")

print("\n=== P&L that SHOULD show ===")
from profit_loss import calculate_unrealized_pnl

current_prices = {}
for h in holdings:
    sym = h['symbol']
    resolved, _ = resolve_symbol(sym.replace('.NS', '').replace('.BO', ''))
    price = fetch_latest_price(resolved)
    if price:
        current_prices[sym] = price
        print(f"{sym}: buy Rs{h['average_price']} -> current Rs{price}")
    else:
        current_prices[sym] = h['average_price']

pnl = calculate_unrealized_pnl(holdings, current_prices)
print(f"\nFinal P&L: {pnl['summary']}")