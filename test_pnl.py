from db_manager import DBManager
from data_fetch import fetch_latest_price
from profit_loss import calculate_unrealized_pnl

db = DBManager('database.db')

holdings = db.get_portfolio_as_dataframe(1).to_dict('records')
print(f"Holdings: {holdings}")

current_prices = {}
for h in holdings:
    symbol = h['symbol']
    price = fetch_latest_price(symbol)
    print(f"{symbol}: buy={h['average_price']}, live={price}")
    current_prices[symbol] = price if price else h['average_price']

pnl = calculate_unrealized_pnl(holdings, current_prices)
print(f"\nP&L: {pnl}")