import sqlite3

conn = sqlite3.connect('database.db')
cur = conn.cursor()

# Update IOC to show profit
cur.execute('UPDATE portfolio SET average_price = 100.0 WHERE symbol="IOC.NS"')

# Update M&M to show profit  
cur.execute('UPDATE portfolio SET average_price = 2500.0 WHERE symbol="M&M.NS"')

# Update WIPRO to show loss
cur.execute('UPDATE portfolio SET average_price = 300.0 WHERE symbol="WIPRO.NS"')

conn.commit()
print("Updated buy prices to show different P&L:")
print("IOC: buy=100, cur=145.88 = +45% profit")
print("M&M: buy=2500, cur=3200.2 = +22% profit") 
print("WIPRO: buy=300, cur=204.32 = -32% loss")